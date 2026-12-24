"""Regression for Windows path/descriptor timestamp differences."""
import hashlib
from pathlib import Path
from types import SimpleNamespace
import stat
import tempfile
import unittest
from unittest.mock import patch
import reprostamp

def record(ctime, inode=42, size=3, mtime=500):
    return SimpleNamespace(st_mode=stat.S_IFREG,st_dev=1,st_ino=inode,
                           st_size=size,st_mtime_ns=mtime,st_ctime_ns=ctime,
                           st_file_attributes=0)

class WindowsStatTests(unittest.TestCase):
    def test_cross_api_ctime_difference(self):
        with patch.object(reprostamp.os,"name","nt"):
            self.assertTrue(reprostamp.same_file_across_apis(record(100),record(200)))
            self.assertFalse(reprostamp.same_file_across_apis(record(100),record(200,inode=43)))
            self.assertFalse(reprostamp.same_file_across_apis(record(100),record(200,mtime=501)))
    def test_posix_ctime_difference_rejected(self):
        with patch.object(reprostamp.os,"name","posix"):
            self.assertFalse(reprostamp.same_file_across_apis(record(100),record(200)))
    def test_consistent_within_each_api(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"data";p.write_bytes(b"abc")
            with patch.object(reprostamp.os,"name","nt"), patch.object(type(p),"lstat",return_value=record(100)), patch.object(reprostamp.os,"fstat",return_value=record(200)):
                self.assertEqual(reprostamp.digest(p)["sha256"],hashlib.sha256(b"abc").hexdigest())
            with patch.object(reprostamp.os,"name","nt"), patch.object(type(p),"lstat",return_value=record(100)), patch.object(reprostamp.os,"fstat",side_effect=[record(200),record(201)]):
                with self.assertRaisesRegex(ValueError,"changed while reading"):
                    reprostamp.digest(p)
    def test_edited_existing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"data";p.write_bytes(b"abc");p.write_bytes(b"def")
            self.assertEqual(reprostamp.digest(p)["sha256"],hashlib.sha256(b"def").hexdigest())
