# -*- coding: utf-8 -*-
"""标题品牌化校验 —— 脱敏示例

演示原系统的规则结构：单源规则模块 + BLOCKER/WARNING 两级判定 +
配置化参数（品牌名/阈值/词表）。品牌名与词表均为虚构演示数据，
真实系统的品牌规范原文未包含。

设计要点（与原系统一致）：
- 判定集中在一个模块，生产卡闸门、AI 提示词、发布前检查器共用；
- BLOCKER 阻断生产且不进 AI 环节；WARNING 只记录；
- 参数可由配置文件覆盖，配置缺失时回退内置默认。
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# ---------- 配置（演示值，可由外部配置覆盖） ----------
BRAND = "示例品牌"
TITLE_MAX_CHARS = 32          # 超过记 WARNING
BRAND_LATE_POSITION = 12      # 品牌出现位置晚于此记 WARNING
TOPIC_WORDS = ("节能", "智能化", "数据", "设备")  # 行业主题词（演示）
LOW_VALUE_PHRASES = ("震惊", "速看", "必看")       # 低价值表达（演示）

_NUMBERING_RE = re.compile(r"^\s*(第\s*\d+\s*[期篇]|NO\.?\s*\d+|\d{4}[-/]\d{1,2})")


@dataclass
class Finding:
    level: str   # "BLOCKER" | "WARNING"
    code: str
    msg: str


def check_title(title: str, *, recent_titles: tuple[str, ...] = ()) -> list[Finding]:
    """返回全部命中项；调用方用 verdict() 决定是否阻断。"""
    findings: list[Finding] = []
    title = (title or "").strip()

    # ----- BLOCKER：阻断生产 -----
    if not title:
        findings.append(Finding("BLOCKER", "EMPTY", "标题为空"))
        return findings
    if BRAND not in title:
        findings.append(Finding("BLOCKER", "NO_BRAND", "标题缺品牌归属"))
    if _NUMBERING_RE.match(title):
        findings.append(Finding("BLOCKER", "NUMBERING", "编号式标题"))
    if title.startswith(BRAND) and len(title) <= len(BRAND) + 2:
        findings.append(Finding("BLOCKER", "MECHANICAL", "机械品牌化：仅品牌拼接"))
    if not any(w in title for w in TOPIC_WORDS):
        findings.append(Finding("BLOCKER", "OFF_TOPIC", "与行业主题无关"))
    if any(p in title for p in LOW_VALUE_PHRASES):
        findings.append(Finding("BLOCKER", "LOW_VALUE", "低价值表达"))

    # ----- WARNING：只记录 -----
    if len(title) > TITLE_MAX_CHARS:
        findings.append(Finding("WARNING", "TOO_LONG", f"标题过长（{len(title)} 字）"))
    pos = title.find(BRAND)
    if pos > BRAND_LATE_POSITION:
        findings.append(Finding("WARNING", "BRAND_LATE", "品牌位置靠后"))
    if "：" in title[:6] or ":" in title[:6]:
        findings.append(Finding("WARNING", "LABEL_COLON", "标签式冒号前缀"))
    if title in recent_titles:
        findings.append(Finding("WARNING", "DUPLICATE", "与近期标题重复"))

    return findings


def verdict(findings: list[Finding]) -> str:
    if any(f.level == "BLOCKER" for f in findings):
        return "BLOCKED"      # 阻断：不进 AI 环节
    if findings:
        return "PASS_WITH_WARNINGS"
    return "PASS"


if __name__ == "__main__":
    demos = [
        "示例品牌：工业节能数据如何落到设备层",   # 预期 PASS
        "震惊！这个方法速看",                       # 预期 BLOCKED
        "第 12 期：智能化改造观察",                 # 预期 BLOCKED（编号式+缺品牌）
    ]
    for t in demos:
        fs = check_title(t)
        print(t, "->", verdict(fs), [(f.level, f.code) for f in fs])
