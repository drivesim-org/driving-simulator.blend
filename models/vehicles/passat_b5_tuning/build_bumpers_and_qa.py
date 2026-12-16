#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сборка 8 обновлённых бамперов Passat B5.5 (3BG) + студийная QA-съёмка обоих листов (dashboards.jpg, bumpers.jpg)."""
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
if BASE not in sys.path:
    sys.path.insert(0, BASE)

import build_passat_bumpers as bb
import render_qa_sheets as rq


def main():
    bb.main()
    rq.render_dashboards()
    rq.render_bumpers()
    print("=== BUMPERS + DASH/BUMPER QA COMPLETE ===")


if __name__ == "__main__":
    main()
