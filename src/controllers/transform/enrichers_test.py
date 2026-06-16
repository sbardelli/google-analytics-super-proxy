#!/usr/bin/python2.7
#
# Copyright 2013 Google Inc. All Rights Reserved.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#    http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Unit tests for the pure Instagram enrichment logic.

These tests have no App Engine or network dependencies and can be run with a
plain Python interpreter:

  PYTHONPATH=src python -m unittest \
      controllers.transform.enrichers_test
"""

__author__ = 'pete.frisella@gmail.com (Pete Frisella)'

import copy
import unittest

from controllers.transform import enrichers


def _SampleContent():
  """Returns a small Core Reporting API style response for tests."""
  return {
      'columnHeaders': [
          {'name': 'ga:dimension1', 'dataType': 'STRING'},
          {'name': 'ga:sessions', 'dataType': 'INTEGER'}
      ],
      'rows': [
          ['media_a', '100'],
          ['media_b', '200'],
          ['media_unknown', '300']
      ]
  }


class GetJoinColumnIndexTest(unittest.TestCase):

  def testFindsColumn(self):
    headers = _SampleContent()['columnHeaders']
    self.assertEqual(0, enrichers.GetJoinColumnIndex(headers, 'ga:dimension1'))
    self.assertEqual(1, enrichers.GetJoinColumnIndex(headers, 'ga:sessions'))

  def testMissingColumnReturnsNone(self):
    headers = _SampleContent()['columnHeaders']
    self.assertIsNone(enrichers.GetJoinColumnIndex(headers, 'ga:nope'))

  def testEmptyInputsReturnNone(self):
    self.assertIsNone(enrichers.GetJoinColumnIndex(None, 'ga:dimension1'))
    self.assertIsNone(enrichers.GetJoinColumnIndex([], 'ga:dimension1'))
    self.assertIsNone(enrichers.GetJoinColumnIndex([{'name': 'x'}], None))


class EnrichWithInstagramTest(unittest.TestCase):

  def setUp(self):
    self.content = _SampleContent()
    self.instagram_data = {
        'media_a': {'impressions': 540, 'likes': 30},
        'media_b': {'impressions': 12, 'likes': 4}
    }
    self.metrics = ('impressions', 'likes')

  def testAppendsHeaders(self):
    result = enrichers.EnrichWithInstagram(
        self.content, self.instagram_data, 'ga:dimension1', self.metrics)
    names = [h['name'] for h in result['columnHeaders']]
    self.assertEqual(
        ['ga:dimension1', 'ga:sessions',
         'instagram:impressions', 'instagram:likes'],
        names)
    # New headers are integer metric columns.
    self.assertEqual('INTEGER', result['columnHeaders'][-1]['dataType'])
    self.assertEqual('METRIC', result['columnHeaders'][-1]['columnType'])

  def testJoinsValuesOntoRows(self):
    result = enrichers.EnrichWithInstagram(
        self.content, self.instagram_data, 'ga:dimension1', self.metrics)
    self.assertEqual(['media_a', '100', '540', '30'], result['rows'][0])
    self.assertEqual(['media_b', '200', '12', '4'], result['rows'][1])

  def testMissingMatchUsesMissingValue(self):
    result = enrichers.EnrichWithInstagram(
        self.content, self.instagram_data, 'ga:dimension1', self.metrics,
        missing_value=0)
    self.assertEqual(['media_unknown', '300', '0', '0'], result['rows'][2])

  def testMissingMetricForMatchedRowUsesMissingValue(self):
    data = {'media_a': {'impressions': 540}}  # no 'likes'
    result = enrichers.EnrichWithInstagram(
        self.content, data, 'ga:dimension1', self.metrics, missing_value=0)
    self.assertEqual(['media_a', '100', '540', '0'], result['rows'][0])

  def testDoesNotMutateInput(self):
    original = copy.deepcopy(self.content)
    enrichers.EnrichWithInstagram(
        self.content, self.instagram_data, 'ga:dimension1', self.metrics)
    self.assertEqual(original, self.content)

  def testUnknownJoinColumnReturnsContentUnchanged(self):
    result = enrichers.EnrichWithInstagram(
        self.content, self.instagram_data, 'ga:doesNotExist', self.metrics)
    self.assertEqual(self.content['columnHeaders'], result['columnHeaders'])
    self.assertEqual(self.content['rows'], result['rows'])

  def testNoMetricsReturnsCopyUnchanged(self):
    result = enrichers.EnrichWithInstagram(
        self.content, self.instagram_data, 'ga:dimension1', ())
    self.assertEqual(self.content, result)

  def testEmptyContentReturnsAsIs(self):
    self.assertIsNone(enrichers.EnrichWithInstagram(
        None, self.instagram_data, 'ga:dimension1', self.metrics))
    self.assertEqual({}, enrichers.EnrichWithInstagram(
        {}, self.instagram_data, 'ga:dimension1', self.metrics))

  def testEmptyInstagramDataFillsMissingValues(self):
    result = enrichers.EnrichWithInstagram(
        self.content, {}, 'ga:dimension1', self.metrics, missing_value=0)
    self.assertEqual(['media_a', '100', '0', '0'], result['rows'][0])

  def testRowShorterThanJoinIndexIsFilled(self):
    content = {
        'columnHeaders': [
            {'name': 'ga:sessions', 'dataType': 'INTEGER'},
            {'name': 'ga:dimension1', 'dataType': 'STRING'}
        ],
        'rows': [['100']]  # missing the join cell
    }
    result = enrichers.EnrichWithInstagram(
        content, self.instagram_data, 'ga:dimension1', self.metrics,
        missing_value=0)
    self.assertEqual(['100', '0', '0'], result['rows'][0])


if __name__ == '__main__':
  unittest.main()
