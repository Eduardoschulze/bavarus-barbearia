"""Arquivo usado pela AlwaysData (site do tipo "Python WSGI").

A AlwaysData procura uma variável chamada `application`.
"""

from app import app as application  # noqa: F401
