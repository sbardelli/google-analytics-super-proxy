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

"""Pure functions to enrich a GA Core Reporting response with extra columns.

These functions contain no network or App Engine dependencies so they can be
unit-tested in isolation. The I/O side (fetching Instagram data) lives in
controllers/util/instagram_helper.py.

  GetJoinColumnIndex: Finds the index of the join column in the headers.
  EnrichWithInstagram: Appends Instagram metric columns to a GA response.
"""

__author__ = 'pete.frisella@gmail.com (Pete Frisella)'

import copy


# The Google Charts / GA dataType used for the appended Instagram metric
# columns. Instagram insight metrics are integer counts.
METRIC_DATA_TYPE = 'INTEGER'


def GetJoinColumnIndex(column_headers, join_column):
  """Returns the index of the join column within the column headers.

  Args:
    column_headers: A list of dicts as found in a Core Reporting API response.
                    e.g. [{'name': 'ga:pagePath', 'dataType': 'STRING'}, ...]
    join_column: The name of the column header to locate.

  Returns:
    The integer index of the matching column header, or None if it is not
    present.
  """
  if not column_headers or not join_column:
    return None

  for index, header in enumerate(column_headers):
    if header.get('name') == join_column:
      return index
  return None


def EnrichWithInstagram(content, instagram_data, join_column, metrics,
                        missing_value=0):
  """Appends Instagram metric columns to a Core Reporting API response.

  For each row in the response, the value in the join column is used to look up
  the corresponding Instagram metrics in instagram_data. The requested metrics
  are then appended, in order, as new columns. Rows without a match are filled
  with missing_value so every row keeps the same column count.

  The input content is not mutated; a deep copy is returned.

  Args:
    content: A dict representing the Core Reporting API JSON response to enrich.
    instagram_data: A dict mapping a join value (string) to a dict of
                    {metric_name: value}. e.g.
                    {'17895...': {'impressions': 540, 'reach': 410}}
    join_column: The name of the GA column header whose cell value is used to
                 join each row to instagram_data.
    metrics: An ordered iterable of Instagram metric names to append as columns.
    missing_value: The value to use when a metric is unavailable for a row.

  Returns:
    A new dict, the enriched Core Reporting API response. If the content is
    empty, has no metrics requested, or the join column is not present, the
    original content is returned unchanged (a copy).
  """
  if not content:
    return content

  metrics = list(metrics or [])
  if not metrics:
    return copy.deepcopy(content)

  enriched = copy.deepcopy(content)
  column_headers = enriched.get('columnHeaders')

  join_index = GetJoinColumnIndex(column_headers, join_column)
  if join_index is None:
    return enriched

  # Append a header for each Instagram metric.
  for metric in metrics:
    column_headers.append({
        'name': 'instagram:%s' % metric,
        'columnType': 'METRIC',
        'dataType': METRIC_DATA_TYPE
    })

  instagram_data = instagram_data or {}
  for row in enriched.get('rows', []):
    # Defensive: a row shorter than the join index can't be joined.
    if join_index < len(row):
      join_value = row[join_index]
    else:
      join_value = None

    metric_values = instagram_data.get(join_value, {})
    for metric in metrics:
      value = metric_values.get(metric, missing_value)
      # GA response cell values are strings; keep new columns consistent.
      row.append(str(value))

  return enriched
