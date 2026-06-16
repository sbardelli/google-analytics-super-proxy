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

"""Configuration options for the application.

  OAuth 2.0 Client Settings:
    Visit the APIs Console (https://code.google.com/apis/console/) to create or
    obtain client details for a project.
    Authorized Redirect URIs for your client should include the hostname of your
    app with /admin/auth appended to the end.
    e.g. http://example.appspot.com/admin/auth

  XSRF Settings:
    This is used to generate a unique key for each user of the app.
    Replace this with a unique phrase or random set of characters.
    Keep this a secret.
"""

__author__ = 'pete.frisella@gmail.com (Pete Frisella)'

# OAuth 2.0 Client Settings
AUTH_CONFIG = {
    'OAUTH_CLIENT_ID': 'REPLACE THIS WITH YOUR CLIENT ID',
    'OAUTH_CLIENT_SECRET': 'REPLACE THIS WITH YOUR CLIENT SECRET',

    # E.g. Local Dev Env on port 8080: http://localhost:8080
    # E.g. Hosted on App Engine: https://your-application-id.appspot.com
    'OAUTH_REDIRECT_URI': '%s%s' % (
        'https://REPLACE_THIS_WITH_YOUR_APPLICATION_NAME.appspot.com OR http://localhost:8080',
        '/admin/auth')
}

# XSRF Settings
XSRF_KEY = 'REPLACE THIS WITH A SECRET PHRASE THAT SHOULD NOT BE SHARED'

# Instagram Enrichment Settings
#
# Used by the 'instagram' response format to augment a Google Analytics
# response with Instagram metrics. See project.md for the design.
#
#   ACCESS_TOKEN: A (long-lived) Instagram Graph API access token.
#   IG_USER_ID: The Instagram Business/Creator account id whose media insights
#     are read.
#   API_BASE: Base URL for the Instagram Graph API.
#   JOIN_COLUMN: The Google Analytics columnHeaders name whose cell value
#     identifies the Instagram media to join each row to.
#   METRICS: The ordered list of Instagram insight metrics to append as columns.
#   CACHE_SECONDS: How long fetched Instagram data is cached in memcache.
#   MISSING_VALUE: Value used when a metric is unavailable for a row.
INSTAGRAM_CONFIG = {
    'ACCESS_TOKEN': 'REPLACE THIS WITH YOUR INSTAGRAM GRAPH API ACCESS TOKEN',
    'IG_USER_ID': 'REPLACE THIS WITH YOUR INSTAGRAM BUSINESS ACCOUNT ID',
    'API_BASE': 'https://graph.facebook.com/v19.0',
    'JOIN_COLUMN': 'ga:dimension1',
    'METRICS': ('impressions', 'reach', 'likes', 'comments', 'saved'),
    'CACHE_SECONDS': 3600,
    'MISSING_VALUE': 0
}
