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

"""Client for fetching Instagram metrics used by the 'instagram' format.

Fetches media insights from the Instagram Graph API and shapes them into a
lookup keyed by media id, suitable for the pure enrichment logic in
controllers/transform/enrichers.py. Results are cached in memcache to avoid
hitting the Instagram API on every public request.

  GetInstagramData: Returns (and caches) a {media_id: {metric: value}} lookup.
  FetchInstagramMedia: Lists the configured account's media from the Graph API.
  FetchMediaInsights: Fetches insight metrics for a single media id.
  BuildInsightLookup: Builds the join lookup from media + insights responses.
"""

__author__ = 'pete.frisella@gmail.com (Pete Frisella)'

import json
import urllib

import config

from google.appengine.api import memcache
from google.appengine.api import urlfetch


# memcache key for the assembled Instagram lookup.
_CACHE_KEY = 'instagram-insight-lookup'

# Instagram media fields that double as insight-like metrics already present on
# the media object (so we avoid an extra insights call for them).
_MEDIA_FIELD_METRICS = frozenset(['likes', 'comments'])

# Map of our metric name -> the media object field that carries its count.
_MEDIA_FIELD_FOR_METRIC = {
    'likes': 'like_count',
    'comments': 'comments_count'
}


def GetInstagramData(instagram_config=None):
  """Returns a {media_id: {metric: value}} lookup, using memcache when possible.

  Args:
    instagram_config: Optional config dict (defaults to config.INSTAGRAM_CONFIG).
                      Mainly an injection point for testing.

  Returns:
    A dict mapping each media id (string) to a dict of {metric_name: int}. An
    empty dict is returned if the Instagram API cannot be reached or returns no
    data, so enrichment degrades gracefully rather than failing the request.
  """
  if instagram_config is None:
    instagram_config = config.INSTAGRAM_CONFIG

  cached = memcache.get(_CACHE_KEY)
  if cached is not None:
    return cached

  metrics = list(instagram_config.get('METRICS', ()))
  media_items = FetchInstagramMedia(instagram_config)

  # Metrics that must come from the dedicated insights endpoint.
  insight_metrics = [m for m in metrics if m not in _MEDIA_FIELD_METRICS]

  insights_by_media = {}
  for media in media_items:
    media_id = media.get('id')
    if not media_id:
      continue
    if insight_metrics:
      insights_by_media[media_id] = FetchMediaInsights(
          media_id, insight_metrics, instagram_config)

  lookup = BuildInsightLookup(media_items, insights_by_media, metrics)

  memcache.set(_CACHE_KEY, lookup,
               time=instagram_config.get('CACHE_SECONDS', 3600))
  return lookup


def _FetchJson(url):
  """Fetches a URL and returns the parsed JSON, or None on any failure.

  Args:
    url: The fully-formed request URL.

  Returns:
    The parsed JSON dict, or None if the request or parse failed.
  """
  try:
    response = urlfetch.fetch(url=url, deadline=60)
    return json.loads(response.content)
  except (ValueError, TypeError, AttributeError, urlfetch.Error):
    return None


def FetchInstagramMedia(instagram_config):
  """Lists media for the configured Instagram account.

  Args:
    instagram_config: The Instagram config dict.

  Returns:
    A list of media dicts as returned by the Graph API (may be empty).
  """
  params = urllib.urlencode({
      'fields': 'id,caption,like_count,comments_count',
      'access_token': instagram_config.get('ACCESS_TOKEN', '')
  })
  url = '%s/%s/media?%s' % (
      instagram_config.get('API_BASE', ''),
      instagram_config.get('IG_USER_ID', ''),
      params)

  data = _FetchJson(url)
  if not data:
    return []
  return data.get('data', [])


def FetchMediaInsights(media_id, insight_metrics, instagram_config):
  """Fetches insight metrics for a single media id.

  Args:
    media_id: The Instagram media id.
    insight_metrics: A list of insight metric names to request.
    instagram_config: The Instagram config dict.

  Returns:
    A dict of {metric_name: int_value} for the metrics that were returned.
  """
  if not insight_metrics:
    return {}

  params = urllib.urlencode({
      'metric': ','.join(insight_metrics),
      'access_token': instagram_config.get('ACCESS_TOKEN', '')
  })
  url = '%s/%s/insights?%s' % (
      instagram_config.get('API_BASE', ''), media_id, params)

  data = _FetchJson(url)
  if not data:
    return {}

  metrics = {}
  for item in data.get('data', []):
    name = item.get('name')
    values = item.get('values', [])
    if name and values:
      metrics[name] = values[0].get('value', 0)
  return metrics


def BuildInsightLookup(media_items, insights_by_media, metrics):
  """Assembles the {media_id: {metric: value}} join lookup.

  Combines metrics that live on the media object (likes, comments) with metrics
  fetched from the insights endpoint.

  Args:
    media_items: The list of media dicts from FetchInstagramMedia.
    insights_by_media: A dict of {media_id: {metric: value}} from the insights
                       endpoint.
    metrics: The ordered list of metric names that were requested.

  Returns:
    A dict mapping media id -> {metric_name: value}.
  """
  lookup = {}
  for media in media_items:
    media_id = media.get('id')
    if not media_id:
      continue

    media_metrics = {}
    for metric in metrics:
      if metric in _MEDIA_FIELD_METRICS:
        field = _MEDIA_FIELD_FOR_METRIC.get(metric)
        media_metrics[metric] = media.get(field, 0)
      else:
        media_metrics[metric] = insights_by_media.get(
            media_id, {}).get(metric, 0)

    lookup[media_id] = media_metrics
  return lookup
