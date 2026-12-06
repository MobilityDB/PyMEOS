from ...collection.collection import GeogSet, GeomSet, GeoSet

# The names a released PyMEOS gave the classes the catalog names GeomSet and
# GeogSet, kept one release
GeometrySet = GeomSet
GeographySet = GeogSet

__all__ = ["GeoSet", "GeomSet", "GeogSet", "GeometrySet", "GeographySet"]
