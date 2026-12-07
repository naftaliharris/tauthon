__all__ = ['HTTPServer', 'BaseHTTPRequestHandler', 'SimpleHTTPRequestHandler',
           'CGIHTTPRequestHandler']

from BaseHTTPServer import HTTPServer, BaseHTTPRequestHandler
from CGIHTTPServer import (CGIHTTPRequestHandler, executable, nobody_uid,
                           _url_collapse_path)
from SimpleHTTPServer import SimpleHTTPRequestHandler, test

if __name__ == '__main__':
    test()
