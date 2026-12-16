#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Полная пересборка 4 щитков + 8 бамперов Passat B5.5 (3BG) и студийная QA-съёмка dashboards.jpg + bumpers.jpg."""
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
if BASE not in sys.path:
    sys.path.insert(0, BASE)

import build_passat_dashboards as bd
import build_passat_bumpers as bb
import render_qa_sheets as rq


def main():
    bd.main()
    bb.main()
    rq.render_dashboards()
    rq.render_bumpers()
    print("=== ALL BUILD + QA COMPLETE ===")


if __name__ == "__main__":
    main()
