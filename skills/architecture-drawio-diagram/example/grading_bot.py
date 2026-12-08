#!/usr/bin/env python3
"""Example: architecture of a Discord grading bot for an online course challenge.

    python3 example/grading_bot.py   ->  example/out/architecture.{drawio,png}

Needs four logos in example/icons/: discord.png, supabase.png, googlesheets.png, googlegemini.png
(square, transparent, CC0 or allowed by the brand guidelines; see SKILL.md "Logos").
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
from drawio_kit import ACCENT, Diagram  # noqa: E402

DISCORD = "#5865F2"
d = Diagram(icons_dir=HERE / "icons", font="Pretendard")

d.title("Course challenge Discord grading bot", 40, 20)
participant = d.actor("Participant", 120, 90)

d.container("Discord server (entry)", "discord", 40, 230, 300, 190, stroke=DISCORD, fill="#f7f8ff")
welcome = d.logo_node("#welcome<br>/start", "discord", 70, 280, 80)
week = d.logo_node("6 weekly channels<br>/feedback (1 JSON attached)", "discord", 200, 280, 80)

d.container("Supabase Edge Function (one bot)", "supabase", 40, 490, 1120, 190)
verify = d.step("Ed25519 signature check<br>'processing' reply within 3 s", 70, 560, 200, 80)
redact = d.step("Credential masking<br>credentials, token, secret<br>-> [REDACTED]", 330, 560, 220, 80)
sim = d.step("Similarity (6 reference workflows built in)<br>node count 20% + types 30% + settings 50%", 610, 560, 260, 80)
tier = d.step("3-way verdict<br>&gt;=95% certify only<br>70-95% AI<br>&lt;70% AI + author", 930, 540, 200, 120, shape="rhombus;")

sheets = d.logo_node("Google Sheets<br>registrant list", "googlesheets", 120, 770)
storage = d.logo_node("Supabase Storage<br>bucket (masked JSON)", "supabase", 390, 770)
gemini = d.logo_node("Gemini 2.5 Flash<br>(thinking off)", "googlegemini", 700, 770)

d.container("Discord server (reply)", "discord", 880, 740, 280, 290, stroke=DISCORD, fill="#f7f8ff")
reply = d.logo_node("Bot reply<br>summary + suggestions + @operator", "discord", 980, 800, 80)
thread = d.step("Author's thread comment", 920, 960, 200, 50, stroke=DISCORD)

d.edge(participant, welcome, "course nickname", exit_=(0.3, 1), entry=(0.5, 0), pos=-0.6, offset=(-44, 0))
d.edge(participant, week, "workflow .json", exit_=(0.7, 1), entry=(0.5, 0), pos=-0.6, offset=(48, 0))
d.edge(welcome, verify, "verify request", exit_=(0.5, 1), entry=(0.3, 0))
d.edge(week, verify, "slash command (signed)", exit_=(0.5, 1), entry=(0.7, 0))
d.edge(verify, redact)
d.edge(redact, sim)
d.edge(sim, tier)
d.edge(verify, sheets, "nickname lookup (read only, 5-min cache)", exit_=(0.5, 1), entry=(0.5, 0))
d.edge(redact, storage, "store (added in week 2)", exit_=(0.5, 1), entry=(0.5, 0))
d.edge(tier, gemini, "called only below 95%<br>summary, suggestions (JSON) back", both=True, exit_=(0.5, 1), entry=(0.5, 0),
       points=((1030, 720), (748, 720)), pos=0.1, offset=(0, -22))
d.edge(tier, reply, "follow-up message", exit_=(0.5, 1), entry=(0.5, 0))
d.edge(reply, thread, "a person continues", dashed=True, exit_=(0.5, 1), entry=(0.5, 0), pos=0.55, offset=(52, 0))

d.credit("© 2026 Your Name. Source: bot source code (as operated in 2026-05)", 560, 1050)
d.render(HERE / "out" / "architecture.drawio", HERE / "out" / "architecture.png")
