"""Longitude and latitude to map position: metres east and south of midtown, north up, no stretching.
index.html has the same formula in toWorld(), for the location dot."""
import numpy as np
LON0,LAT0=-73.9790,40.7420
KX=111320*np.cos(np.radians(40.73)); KY=111050
def world(lon,lat):
    return (np.asarray(lon,float)-LON0)*KX, -(np.asarray(lat,float)-LAT0)*KY
