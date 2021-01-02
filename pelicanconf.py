#!/usr/bin/env python
# -*- coding: utf-8 -*- #

AUTHOR = "maxmcl"
SITENAME = "maxmcl.bitbucket.io"
SITEURL = ""

PATH = "content"
ARTICLE_PATHS = ["blog"]
ARTICLE_EXCLUDES = ["blog/authors", "blog/categories", "blog/tags", "blog/notebooks"]
PAGE_PATHS = [""]

STATIC_URL = "{path}"

TIMEZONE = "EST"
DEFAULT_LANG = "en"

THEME = "m.css/pelican-theme"
THEME_STATIC_DIR = "static/"

STATIC_PATHS = ["static"]
EXTRA_PATH_METADATA = {
    "static/favicon.ico": {"path": "favicon.ico"},
}

PLUGIN_PATHS = ["m.css/plugins"]
PLUGINS = ["m.htmlsanity", "m.metadata", "m.components", "m.alias", "m.code", "m.math"]

# Other m.css settings
M_CSS_FILES = [
    "https://fonts.googleapis.com/css?family=Source+Sans+Pro:400,400i,600,"
    "600i%7CSource+Code+Pro:400,400i,600",
    "/static/m-dark.css",
]
M_THEME_COLOR = "#22272e"
M_FAVICON = ("favicon.ico", "image/x-ico")
M_SITE_LOGO = "favicon.ico"
M_LINKS_NAVBAR1 = [
    ("Contact", "contact/", "contact", []),
]
M_SOCIAL_IMAGE = "static/favicon.ico"

FEED_ATOM = None
FEED_ALL_ATOM = None
CATEGORY_FEED_ATOM = None
TRANSLATION_FEED_ATOM = None
AUTHOR_FEED_ATOM = None
AUTHOR_FEED_RSS = None

PAGE_URL = "{slug}/"
PAGE_SAVE_AS = "{slug}/index.html"
ARCHIVES_URL = "examples/"
ARCHIVES_SAVE_AS = "examples/index.html"
ARTICLE_URL = "{slug}/"  # category is part of the slug (i.e., examples)
ARTICLE_SAVE_AS = "{slug}/index.html"
AUTHOR_URL = "author/{slug}/"
AUTHOR_SAVE_AS = "author/{slug}/index.html"
CATEGORY_URL = "category/{slug}/"
CATEGORY_SAVE_AS = "category/{slug}/index.html"
TAG_URL = "tag/{slug}/"
TAG_SAVE_AS = "tag/{slug}/index.html"

SLUGIFY_SOURCE = "basename"
PATH_METADATA = "(?P<slug>.+).rst"
