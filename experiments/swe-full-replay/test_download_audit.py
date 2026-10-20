"""Prevent missing-to-failure coercion and metadata/provenance mistakes."""
from pathlib import Path
import tempfile
import unittest

from download_audit import cached_fetch, classify, git_sha, metadata


class SourceAuditTests(unittest.TestCase):
    def test_compact_contract_and_explicit_missing_remain_distinct(self):
        data={'no_generation':['a'],'no_logs':['b'],'resolved':['c']}
        status,observed=classify(data,['a','b','c','d'])
        self.assertEqual(observed,{'a':None,'b':None,'c':1,'d':0})
        self.assertEqual(status['d'],'evaluated_unresolved')
        legacy={'generated':['a','b','c','d'],'applied':['b','c','d'],
                'test_timeout':['b'],'resolved':['c']}
        status,observed=classify(legacy,['a','b','c','d','e'])
        self.assertEqual(observed,{'a':None,'b':None,'c':1,'d':0,'e':None})
        self.assertEqual(status['e'],'unlisted_legacy')

    def test_metadata_flags_preserve_conflicting_source_information(self):
        text="""info:
  name: Sample agent
tags:
  model:
  - claude-3-5-sonnet-20241022
  checked: true
  agent: SWE-agent 1.0
  system:
    attempts: 2+
warning: true
"""
        result=metadata(text,'20240620_sample')
        self.assertEqual(result['model'],['claude-3-5-sonnet-20241022'])
        self.assertEqual(result['scaffold_family'],'SWE-agent')
        self.assertEqual(result['attempts'],'2+')
        self.assertEqual(result['date'],'2024-06-20')
        self.assertEqual(set(result['flags']),{'model_revision_date_after_submission_date','not_declared_single_attempt','official_metadata_warning'})

    def test_offline_cache_verifies_pinned_git_content(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'source.json'
            blob=b'{"resolved": []}\n'
            path.write_bytes(blob)
            self.assertEqual(cached_fetch('https://example.invalid',path,True,git_sha(blob)),blob)
            path.write_bytes(b'changed')
            with self.assertRaises(ValueError):cached_fetch('https://example.invalid',path,True,git_sha(blob))
            with self.assertRaises(FileNotFoundError):cached_fetch('https://example.invalid',Path(folder)/'absent',True)


if __name__=='__main__':
    unittest.main()
