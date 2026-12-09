"""Run the Kaggle CLI with the API token supplied by a network proxy.

The Kaggle CLI checks a token by posting it in a request *body* to an introspection
endpoint, which a header-injecting proxy (Claude Code cloud network secrets) cannot
fill in. This wrapper skips that local check and takes the username from
KAGGLE_USERNAME; every real API call still carries `Authorization: Bearer <token>`,
which the proxy replaces with the stored token.

Run with the Python that has the `kaggle` package (studio.py finds it).
"""
import os
import sys

import kaggle
from kaggle.api.kaggle_api_extended import KaggleApi

KaggleApi._introspect_token = lambda self, token: os.environ.get("KAGGLE_USERNAME") or None
kaggle.api.authenticate()

from kaggle.cli import main  # noqa: E402

sys.exit(main())
