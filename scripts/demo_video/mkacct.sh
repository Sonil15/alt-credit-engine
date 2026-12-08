#!/bin/bash
# usage: mkacct.sh LOGIN -> writes $S/acct_LOGIN.json with login_id/password/user_id
S=/private/tmp/claude-501/s/307337943679/scratchpad
cd "/Users/sonil/Desktop/mini projects/alt-credit-engine"
PW=$(openssl rand -hex 8)
UID_=$(USE_SQLITE=true PYTHONPATH=. .venv/bin/python $S/seed_account.py "$1" "$PW" | awk '{print $2}')
printf '{"login_id":"%s","password":"%s","user_id":"%s"}\n' "$1" "$PW" "$UID_" > $S/acct_$1.json
echo "account $1 ready ($UID_)"
