"""Train severity bands on reported incidents with a chronological holdout."""
from __future__ import annotations
import argparse, json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, balanced_accuracy_score, classification_report, confusion_matrix, f1_score, log_loss, roc_auc_score, roc_curve, precision_recall_curve, average_precision_score
from sklearn.preprocessing import label_binarize
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.preprocessing import LabelEncoder
from xgboost import XGBClassifier

ROOT=Path(__file__).resolve().parents[2]
NUMERIC=['latitude','longitude','month','day_of_year_sin','day_of_year_cos']
CATEGORICAL=['state']
LABELS=['Low','Moderate','High','Extreme']

class XGBoostStringClassifier(BaseEstimator,ClassifierMixin):
    """Adapter that keeps human-readable severity strings around XGBoost."""
    def __init__(self,n_estimators=80,max_depth=6,learning_rate=0.08,random_state=42):
        self.n_estimators=n_estimators; self.max_depth=max_depth; self.learning_rate=learning_rate; self.random_state=random_state
    def fit(self,X,y):
        self.encoder_=LabelEncoder().fit(y); self.classes_=self.encoder_.classes_
        self.model_=XGBClassifier(n_estimators=self.n_estimators,max_depth=self.max_depth,learning_rate=self.learning_rate,subsample=.85,colsample_bytree=.9,objective='multi:softprob',num_class=len(self.classes_),eval_metric='mlogloss',n_jobs=1,random_state=self.random_state,tree_method='hist')
        encoded=self.encoder_.transform(y); counts=np.bincount(encoded); weights=len(encoded)/(len(counts)*counts[encoded])
        self.model_.fit(X,encoded,sample_weight=weights); return self
    def predict(self,X): return self.encoder_.inverse_transform(self.model_.predict(X).astype(int))
    def predict_proba(self,X): return self.model_.predict_proba(X)

def stratified_cap(frame,cap,seed=42):
    if len(frame)<=cap:return frame
    fraction=cap/len(frame)
    pieces=[]
    for _,group in frame.groupby('severity',observed=True):
        n=max(1,round(len(group)*fraction)); pieces.append(group.sample(min(len(group),n),random_state=seed))
    return pd.concat(pieces).sample(frac=1,random_state=seed)

def severity(acres):
    # Fire-size classes grouped into understandable severity bands.
    return pd.cut(pd.to_numeric(acres,errors='coerce'),[-np.inf,9.9,99.9,999.9,np.inf],labels=LABELS)

def train(input_path=ROOT/'data/processed/fpa_fod_2020_2024_clean.csv', output_dir=ROOT/'models'):
    df=pd.read_csv(input_path)
    df['fire_year']=pd.to_numeric(df.fire_year,errors='coerce')
    df['fire_size']=pd.to_numeric(df.fire_size,errors='coerce')
    df['severity']=severity(df.fire_size)
    df=df.dropna(subset=['fire_year','severity']).copy()
    tr=df[df.fire_year.between(2020,2022)]; va=df[df.fire_year.eq(2023)]; te=df[df.fire_year.eq(2024)]
    if min(len(tr),len(va),len(te))==0: raise ValueError('Need non-empty records in train years 2020-22, validation 2023, and test 2024.')
    prep=ColumnTransformer([('num',Pipeline([('impute',SimpleImputer(strategy='median')),('scale',StandardScaler())]),NUMERIC),('cat',Pipeline([('impute',SimpleImputer(strategy='most_frequent')),('onehot',OneHotEncoder(handle_unknown='ignore'))]),CATEGORICAL)],sparse_threshold=0)
    # Compare two candidate models using only the 2023 validation year.
    model_train=stratified_cap(tr,100000)
    # Keep training single-process for robust Windows/VS Code execution.
    candidates={'logistic_regression':LogisticRegression(max_iter=120,class_weight='balanced'),'decision_tree':DecisionTreeClassifier(min_samples_leaf=30,class_weight='balanced',random_state=42),'random_forest':RandomForestClassifier(n_estimators=50,min_samples_leaf=3,class_weight='balanced_subsample',n_jobs=1,random_state=42),'xgboost':XGBoostStringClassifier(),'hist_gradient_boosting':HistGradientBoostingClassifier(max_iter=40,l2_regularization=1.0,random_state=42)}
    metrics={}; best=None; best_score=-1
    for name,clf in candidates.items():
        pipe=Pipeline([('prep',prep),('model',clf)])
        pipe.fit(model_train[NUMERIC+CATEGORICAL],model_train.severity.astype(str))
        pred=pipe.predict(va[NUMERIC+CATEGORICAL]); score=f1_score(va.severity.astype(str),pred,average='macro')
        metrics[name]={'validation_macro_f1':float(score),'validation_balanced_accuracy':float(balanced_accuracy_score(va.severity.astype(str),pred))}
        if score>best_score: best,best_score=pipe,score
    # Refit selected algorithm on train+validation, preserving test for final estimate.
    selected=candidates[max(metrics,key=lambda n:metrics[n]['validation_macro_f1'])]
    final=Pipeline([('prep',ColumnTransformer([('num',Pipeline([('impute',SimpleImputer(strategy='median')),('scale',StandardScaler())]),NUMERIC),('cat',Pipeline([('impute',SimpleImputer(strategy='most_frequent')),('onehot',OneHotEncoder(handle_unknown='ignore'))]),CATEGORICAL)],sparse_threshold=0)),('model',selected)])
    trainval=stratified_cap(df[df.fire_year.le(2023)],150000)
    final.fit(trainval[NUMERIC+CATEGORICAL],trainval.severity.astype(str))
    y=te.severity.astype(str); p=final.predict(te[NUMERIC+CATEGORICAL]); probs=final.predict_proba(te[NUMERIC+CATEGORICAL])
    auc=float(roc_auc_score(y,probs,labels=final.classes_,multi_class='ovr',average='macro'))
    test_metrics={'accuracy':float(accuracy_score(y,p)),'balanced_accuracy':float(balanced_accuracy_score(y,p)),'macro_f1':float(f1_score(y,p,average='macro')),'log_loss':float(log_loss(y,probs,labels=final.classes_)),'roc_auc_ovr_macro':auc,'confusion_matrix':confusion_matrix(y,p,labels=LABELS).tolist(),'classification_report':classification_report(y,p,labels=LABELS,output_dict=True,zero_division=0)}
    result={'target':'final reported fire-size severity conditional on a reported incident','classes':LABELS,'class_definition_acres':{'Low':'<=9.9','Moderate':'10-99.9','High':'100-999.9','Extreme':'>=1000'},'features':NUMERIC+CATEGORICAL,'excluded_leakage_fields':['fire_size','fire_size_class','cause','containment','fire_id'],'split':{'train':'2020-2022','validation':'2023','test':'2024','counts':{'train_available':len(tr),'train_sampled':len(model_train),'validation':len(va),'final_fit_sampled_2020_2023':len(trainval),'test':len(te)}},'validation_candidates':metrics,'selected_model':max(metrics,key=lambda n:metrics[n]['validation_macro_f1']),'test_metrics':test_metrics,'warning':'Not ignition probability, community risk, fire spread, or an emergency forecast. Historical reported incidents only.'}
    output_dir.mkdir(parents=True,exist_ok=True); reports=ROOT/'data/reports'; reports.mkdir(parents=True,exist_ok=True)
    joblib.dump(final,output_dir/'severity_model.joblib'); (reports/'phase_5_model_evaluation.json').write_text(json.dumps(result,indent=2))
    pd.DataFrame([{'model':k,**v} for k,v in metrics.items()]).to_csv(reports/'phase_5_model_comparison.csv',index=False)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(7,6)); ax.imshow(test_metrics['confusion_matrix'],cmap='Blues')
    ax.set(xticks=range(4),yticks=range(4),xticklabels=LABELS,yticklabels=LABELS,xlabel='Predicted',ylabel='Actual',title='2024 held-out confusion matrix')
    for i in range(4):
        for j in range(4): ax.text(j,i,str(test_metrics['confusion_matrix'][i][j]),ha='center',va='center')
    fig.tight_layout(); fig.savefig(reports/'phase_5_confusion_matrix.png',dpi=160); plt.close(fig)
    ybin=label_binarize(y,classes=final.classes_)
    fig,ax=plt.subplots(figsize=(7,6))
    for i,label in enumerate(final.classes_):
        fpr,tpr,_=roc_curve(ybin[:,i],probs[:,i]); ax.plot(fpr,tpr,label=f'{label} (AP={average_precision_score(ybin[:,i],probs[:,i]):.2f})')
    ax.plot([0,1],[0,1],'--',color='gray'); ax.set(xlabel='False positive rate',ylabel='True positive rate',title='One-vs-rest ROC (2024 test)'); ax.legend(); fig.tight_layout(); fig.savefig(reports/'phase_5_roc_curve.png',dpi=160); plt.close(fig)
    fig,ax=plt.subplots(figsize=(7,6))
    for i,label in enumerate(final.classes_):
        precision,recall,_=precision_recall_curve(ybin[:,i],probs[:,i]); ax.plot(recall,precision,label=label)
    ax.set(xlabel='Recall',ylabel='Precision',title='One-vs-rest precision-recall (2024 test)'); ax.legend(); fig.tight_layout(); fig.savefig(reports/'phase_5_precision_recall.png',dpi=160); plt.close(fig)
    fitted=final.named_steps['model']; names=final.named_steps['prep'].get_feature_names_out()
    importance=getattr(fitted,'feature_importances_',None)
    if importance is None and hasattr(fitted,'model_'):
        importance=fitted.model_.feature_importances_
    if importance is None and hasattr(fitted,'coef_'):
        importance=np.mean(np.abs(fitted.coef_),axis=0)
    if importance is not None:
        pd.DataFrame({'feature':names,'importance':importance}).sort_values('importance',ascending=False).to_csv(reports/'phase_5_feature_importance.csv',index=False)
    (reports/'phase_5_training_configuration.json').write_text(json.dumps({'selected':result['selected_model'],'random_state':42,'training_sample_cap':100000,'final_fit_sample_cap':150000,'features':NUMERIC+CATEGORICAL,'target_classes':LABELS,'trained_at_utc':pd.Timestamp.now(tz='UTC').isoformat()},indent=2))
    return result

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--input',type=Path,default=ROOT/'data/processed/fpa_fod_2020_2024_clean.csv'); ap.add_argument('--output-dir',type=Path,default=ROOT/'models'); a=ap.parse_args(); print(json.dumps(train(a.input,a.output_dir),indent=2))
