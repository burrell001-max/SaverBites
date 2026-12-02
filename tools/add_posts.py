# -*- coding: utf-8 -*-
"""Builds any blog post page that is missing and wires it into the blog index,
the sitemap, and the footer social row, without duplicating existing cards.

Usage:
    python tools/add_posts.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_pages import (PUBLISH, ROOT, SITE, add_footer_social, blog_card,
                         post_page, read, write)
from sb_content import POSTS

BLOG_GRID_CLOSE = "        </div> <!-- Closes .blog-grid -->"


def main():
    blog_path = os.path.join(ROOT, "blog.html")
    blog = read(blog_path)
    sitemap_path = os.path.join(ROOT, "sitemap.xml")
    sitemap = read(sitemap_path)

    for post in POSTS:
        path = os.path.join(ROOT, post["slug"])
        if not os.path.exists(path) or os.path.getsize(path) == 0:
            text = post_page(post)
            text = add_footer_social(text)
            write(path, text)
            print("page created:", post["slug"])
        else:
            print("page exists:", post["slug"])

        if 'href="%s"' % post["slug"] in blog:
            print("card exists:", post["slug"])
        elif BLOG_GRID_CLOSE in blog:
            newline = "\r\n" if "\r\n" in blog else "\n"
            card = blog_card(post).replace("\n", newline)
            blog = blog.replace(BLOG_GRID_CLOSE, card + BLOG_GRID_CLOSE, 1)
            write(blog_path, blog)
            print("card added:", post["slug"])
        else:
            print("card insertion point missing:", post["slug"])

        loc = SITE + post["slug"]
        if loc not in sitemap:
            block = (
                "  <url>\r\n"
                "    <loc>%s</loc>\r\n"
                "    <lastmod>%s</lastmod>\r\n"
                "    <priority>0.6</priority>\r\n"
                "  </url>\r\n" % (loc, PUBLISH)
            )
            sitemap = sitemap.replace("</urlset>", block + "</urlset>")
            write(sitemap_path, sitemap)
            print("sitemap entry added:", loc)

    print("blog cards now:", blog.count('class="blog-card"'))


if __name__ == "__main__":
    main()
