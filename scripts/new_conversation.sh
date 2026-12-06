#!/usr/bin/env bash
# إنشاء مجلد محادثة جديد بالهيكل الموحد
# الاستخدام: ./scripts/new_conversation.sh "وصف المحادثة" slug-latin
set -euo pipefail

DESC="${1:?الاستخدام: new_conversation.sh \"الوصف\" slug-latin}"
SLUG="${2:?الاستخدام: new_conversation.sh \"الوصف\" slug-latin}"
DATE="$(date +%F)"
DIR="conversations/${DATE}_${SLUG}"

mkdir -p "$DIR"/{outputs,sources,scripts}

cat > "$DIR/README.md" <<EOF
# ${DESC}

- **التاريخ**: ${DATE}
- **الهدف**: (اكتب هدف المحادثة)
- **المخرجات**: (اكتب قائمة المخرجات)
- **طريقة إعادة الإنتاج**: شغّل السكربتات في مجلد \`scripts/\` بالترتيب.
EOF

echo "✅ تم إنشاء: $DIR"
