"""Longitude and latitude to map position: Manhattan is turned upright and enlarged.
index.html has the same formula in toWorld(), for the location dot."""
import numpy as np
LON0,LAT0=-73.9790,40.7420
KX=111320*np.cos(np.radians(40.73)); KY=111050
P=dict(R=10000.,t0=29.,t1=12.,Rt=14000.)
def world(lon,lat,p=P):
    X=(np.asarray(lon,float)-LON0)*KX; Y=(np.asarray(lat,float)-LAT0)*KY
    r=np.hypot(X,Y)+1e-9
    g=p['R']*np.log1p(r/p['R'])/r
    th=np.radians(p['t1']+(p['t0']-p['t1'])*np.exp(-(r/p['Rt'])**2))
    c,s=np.cos(th),np.sin(th)
    x=(X*c-Y*s)*g; y=(X*s+Y*c)*g
    return x,-y   # y down
