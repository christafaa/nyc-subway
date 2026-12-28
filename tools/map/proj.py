"""Longitude and latitude to map position: metres right of and below midtown, with nothing stretched.
The whole map is turned 29 degrees, the angle of Manhattan's avenues, so the island stands upright on screen.
index.html has the same formula in toWorld(), for the location dot."""
import numpy as np
LON0,LAT0=-73.9790,40.7420
KX=111320*np.cos(np.radians(40.73)); KY=111050
TILT=29.0
C,S=np.cos(np.radians(TILT)),np.sin(np.radians(TILT))
def world(lon,lat):
    e,n=(np.asarray(lon,float)-LON0)*KX,(np.asarray(lat,float)-LAT0)*KY
    return e*C-n*S, -(e*S+n*C)
