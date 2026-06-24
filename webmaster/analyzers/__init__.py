"""Analyzer modules: each inspects a page or site and produces Issues."""

from .seo import analyze_page_seo
from .links import extract_links, extract_images

__all__ = ["analyze_page_seo", "extract_links", "extract_images"]
