"""Beginnings of files. Only they decide about the type, so the rest is made up."""

JPEG = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00" + b"\x00" * 32
PNG = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + b"\x00" * 32
WEBP = b"RIFF\x24\x00\x00\x00WEBPVP8 " + b"\x00" * 32
HEIC = b"\x00\x00\x00\x18ftypheic\x00\x00\x00\x00" + b"\x00" * 32
PDF = b"%PDF-1.7\n" + b"\x00" * 32

HTML = b"<!doctype html><script>alert(1)</script>"
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"/>'
XML_SVG = b'<?xml version="1.0"?>' + SVG
EXE = b"MZ\x90\x00" + b"\x00" * 32
ZIP = b"PK\x03\x04" + b"\x00" * 32
AVI = b"RIFF\x24\x00\x00\x00AVI " + b"\x00" * 32
MP4 = b"\x00\x00\x00\x18ftypisom\x00\x00\x00\x00" + b"\x00" * 32
