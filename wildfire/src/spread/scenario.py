"""Transparent user-driven geometric spread scenario, not a physical forecast."""
import numpy as np
import pandas as pd

def ellipse_scenario(latitude:float,longitude:float,hours:float,rate_m_min:float,wind_kmh:float=0.0,wind_direction_deg:float=0.0,points:int=120):
    if hours<0 or rate_m_min<0: raise ValueError('Hours and spread rate must be non-negative.')
    # User-selected rate; an illustrative wind multiplier and 2:1 ellipse only.
    head=rate_m_min*hours*60*(1+max(0,wind_kmh)/60)
    back=head/3; width=(head+back)/2
    t=np.linspace(0,2*np.pi,points); x=width*np.cos(t); y=(head-back)/2+(head+back)/2*np.sin(t)
    angle=np.deg2rad(wind_direction_deg); east=x*np.cos(angle)+y*np.sin(angle); north=-x*np.sin(angle)+y*np.cos(angle)
    lat=latitude+north/111320; lon=longitude+east/(111320*max(np.cos(np.deg2rad(latitude)),0.15))
    return pd.DataFrame({'latitude':lat,'longitude':lon}),{'head_distance_m':head,'back_distance_m':back,'max_width_m':2*width,'disclaimer':'Illustrative ellipse from user inputs; not an operational or validated wildfire spread forecast.'}
