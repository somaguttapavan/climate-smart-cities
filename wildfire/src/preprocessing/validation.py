"""Structural checks for uploaded wildfire CSVs before any ingestion."""
import pandas as pd

REQUIRED_COLUMNS={'latitude','longitude','discovery_date','fire_size','state'}

def validate_upload(frame:pd.DataFrame)->dict:
    missing=sorted(REQUIRED_COLUMNS-set(frame.columns))
    result={'valid':not missing,'row_count':int(len(frame)),'missing_required_columns':missing,'invalid_coordinate_rows':0,'negative_fire_size_rows':0}
    if missing:return result
    lat=pd.to_numeric(frame.latitude,errors='coerce'); lon=pd.to_numeric(frame.longitude,errors='coerce')
    result['invalid_coordinate_rows']=int((~lat.between(-90,90)|~lon.between(-180,180)).sum())
    size=pd.to_numeric(frame.fire_size,errors='coerce'); result['negative_fire_size_rows']=int(size.lt(0).sum())
    result['valid']=result['invalid_coordinate_rows']==0 and result['negative_fire_size_rows']==0
    return result
