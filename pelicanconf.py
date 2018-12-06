#!/usr/bin/env python
# -*- coding: utf-8 -*- #
from __future__ import unicode_literals
from os import getenv


AUTHOR = 'Maxime McLaughlin'
SITENAME = 'Unexplained Variance'
SITEURL = 'https://maxmcl.bitbucket.io'
SITETITLE = AUTHOR
SITESUBTITLE = 'Data Scientist'
SITEDESCRIPTION = 'Random thoughts about maths, programming and anything remotely related'
SITELOGO = 'https://media.licdn.com/dms/image/C5103AQGqU-6jLmCmvg/profile-displayphoto-shrink_200_200/0?e=1549497600&v=beta&t=-lGV9HlbauF8AXLLAx1Dqh7KfKtzeGvMu2uM_ll3JyQ'
BROWSER_COLOR = '#33333'
PYGMENTS_STYLE = 'colorful'
PATH = 'content'
TIMEZONE = 'EST'
DEFAULT_LANG = 'en'
ICONS_PATH = 'images/icons'

# Feed generation is usually not desired when developing
FEED_ALL_ATOM = None
CATEGORY_FEED_ATOM = None
TRANSLATION_FEED_ATOM = None
AUTHOR_FEED_ATOM = None
AUTHOR_FEED_RSS = None

# Blogroll
LINKS = () 

# Social widget
SOCIAL = (('linkedin', 'https://www.linkedin.com/in/maxime-mclaughlin/'),
          ('github-alt', 'https://bitbucket.org/maxmcl/'),
         )

MENUITEMS = (('Archives', '/archives.html'),
             ('Categories', '/categories.html'),
             ('Tags', '/tags.html'),)

DEFAULT_PAGINATION = 10

# Uncomment following line if you want document-relative URLs when developing
#RELATIVE_URLS = True

MARKUP = ('md', 'ipynb')

PLUGIN_PATHS = ['./plugins']
PLUGINS = ['ipynb.markup']

IGNORE_FILES = ['.ipynb_checkpoints']

THEME = getenv('HOME') + '/pelican-themes/Flex'
