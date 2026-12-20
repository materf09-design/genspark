#!/usr/bin/env python3
"""
يرسل طلباً إلى واجهة المشاركة العامة في ChatGPT، ثم يبني ملف ماركداون
مرتّباً لكل رسائل المحادثة (المستخدم + المساعد) بالترتيب الأصلي.

الاستخدام:
    python3 fetch_and_build.py <conversation_id> <output.md>
مثال:
    python3 fetch_and_build.py 6b27877a-58a8-83eb-8725-7670a7e27f72 ../outputs/ChatGPT_Conversation_Full.md
"""
import datetime
import json
import sys
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")


def fetch_share_json(conversation_id: str) -> dict:
    url = f"https://chatgpt.com/backend-api/share/{conversation_id}"
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode("utf-8"))


def ts(x):
    try:
        return datetime.datetime.fromtimestamp(x, datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    except Exception:
        return ""


def build(d: dict) -> str:
    lin = d["linear_conversation"]
    out = []
    cid = d.get("conversation_id")
    out.append("# " + (d.get("title") or "محادثة"))
    out.append("")
    out.append("> **رابط المحادثة الأصلية:** https://chatgpt.com/share/" + str(cid))
    out.append(">")
    out.append("> **تاريخ الإنشاء:** " + ts(d.get("create_time")))
    out.append("> **آخر تحديث:** " + ts(d.get("update_time")))
    out.append("> **معرّف المحادثة:** `" + str(cid) + "`")
    out.append("> **النموذج الافتراضي في المحادثة:** `" + str(d.get("default_model_slug")) + "`")
    out.append("")
    out.append("---")
    out.append("")

    turn = 0
    assistant_blocks = 0
    stats = {"system": 0, "tool": 0, "thoughts": 0, "recap": 0,
             "mec": 0, "empty": 0, "code": 0, "redacted": 0}

    for node in lin:
        m = node.get("message")
        if not m:
            stats["empty"] += 1
            continue
        role = m["author"]["role"]
        c = m.get("content") or {}
        ct = c.get("content_type", "")

        if role in ("system", "tool"):
            stats[role] += 1
            continue
        if ct == "thoughts":
            stats["thoughts"] += 1
            continue
        if ct == "reasoning_recap":
            stats["recap"] += 1
            continue
        if ct == "model_editable_context":
            stats["mec"] += 1
            continue
        if ct in ("code", "execution_output"):
            txt = (c.get("text") if ct == "code" else c.get("text") or "").strip()
            if not txt:
                stats["empty"] += 1
                continue
            stats["code"] += 1
            label = "🔧 أمر/كود نفّذه المساعد" if ct == "code" else "📤 مخرجات تنفيذ كود"
            lang = "bash" if ct == "code" else "text"
            out.append("")
            out.append(f"<details><summary>{label} (من المحادثة الأصلية)</summary>")
            out.append("")
            out.append(f"```{lang}")
            out.append(txt)
            out.append("```")
            out.append("")
            out.append("</details>")
            out.append("")
            continue

        if ct == "text":
            body = "".join(str(p) for p in c.get("parts", []) if isinstance(p, str))
        elif ct == "multimodal_text":
            segs = []
            for p in c.get("parts", []):
                if isinstance(p, str):
                    segs.append(p)
                elif isinstance(p, dict):
                    if p.get("content_type") == "image_asset_pointer":
                        segs.append("> 🖼️ **[صورة مرفقة بهذه الرسالة — غير مضمّنة في ملف الماركداون]**")
                    else:
                        segs.append(str(p.get("text", "")))
            body = "\n".join(segs)
        else:
            body = ""

        body = body.strip()
        if not body or body in ("The output of this plugin was redacted.",
                                "This code was redacted."):
            stats["redacted" if body else "empty"] += 1
            continue

        atts = (m.get("metadata") or {}).get("attachments") or []
        att_lines = []
        for a in atts:
            nm = a.get("name") or a.get("id")
            sz = a.get("size")
            if sz and sz >= 1024 * 1024:
                szs = f" ({round(sz / 1024 / 1024, 2)} MB)"
            elif sz:
                szs = f" ({round(sz / 1024, 1)} KB)"
            else:
                szs = ""
            att_lines.append(f"- 📎 `{nm}`{szs}")

        if role == "user":
            turn += 1
            out.append("")
            out.append(f"## 👤 المستخدم — الرسالة {turn}")
            out.append("")
            if att_lines:
                out.append("**المرفقات:**")
                out.append("")
                out.extend(att_lines)
                out.append("")
            out.append(body)
            out.append("")
        else:
            assistant_blocks += 1
            out.append("")
            out.append(f"### 🤖 ChatGPT — الرد {turn}")
            out.append("")
            out.append(body)
            out.append("")

    out.append("")
    out.append("---")
    out.append("")
    out.append("## ملاحظات إعداد الملف")
    out.append("")
    out.append("- هذه النسخة تحتوي النص الكامل لرسائل المستخدم وردود المساعد كما وردت في مشاركة ChatGPT، بالترتيب الأصلي.")
    out.append(f"- عدد رسائل المستخدم: **{turn}** — عدد كتل ردود المساعد: **{assistant_blocks}**.")
    out.append("- الكتل القابلة للطي أعلاه (🔧 أوامر/أكواد نفّذها المساعد) جزء من المحادثة الأصلية لكنها ليست نصاً حواريًا.")
    out.append("- لم يُضمَّن: محتوى الملفات المرفقة (الاسم والحجم فقط)، والرسائل النظامية، وسجلّات الأدوات المحجوبة (redacted)، وملخصات التفكير المخفية.")
    out.append("- إحصائية العناصر المستثناة: `" + json.dumps(stats, ensure_ascii=False) + "`")
    return "\n".join(out)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    cid, dest = sys.argv[1], sys.argv[2]
    data = fetch_share_json(cid)
    md = build(data)
    with open(dest, "w", encoding="utf-8") as f:
        f.write(md)
    print(f"OK -> {dest} ({len(md)} chars)")
