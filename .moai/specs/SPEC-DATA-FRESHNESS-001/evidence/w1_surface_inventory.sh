#!/usr/bin/env bash
# 1W 표면 전수 조사 (plan-audit D-1). 읽기 전용 grep 세 축. 실행: bash evidence/w1_surface_inventory.sh (저장소 루트에서)
set -u
FE='--include=*.ts --include=*.tsx'
echo "# HEAD $(git rev-parse --short HEAD)"
echo "## P1 label axis (frontend/src, non-test): 1W | 1주 | '1w' | \"1w\""
grep -rn -E "1W|1주|'1w'|\"1w\"" frontend/src $FE | grep -v __tests__ | grep -v '\.test\.'
echo
echo "## P2 field axis (frontend/src, non-test): chg_1w | w1 | excess_w1 | period_return | Chg1w"
grep -rn -E "chg_1w|Chg1w|\bw1\b|excess_w1|period_return" frontend/src $FE | grep -v __tests__ | grep -v '\.test\.'
echo
echo "## P3 producer axis (backend + my_chart, non-test): CHG_1W | chg_1w | w1 | excess_w1 | \"1w\" | period_return"
grep -rn -E "CHG_1W|chg_1w|\bw1\b|excess_w1|\"1w\"|'1w'|period_return" backend my_chart --include='*.py' | grep -v '/tests/' | grep -v 'test_'
echo
echo "## P4 period-tab consumers: components reading AnalysisParams period"
grep -rln "useAnalysisParams" frontend/src $FE | grep -v __tests__ | grep -v '\.test\.'
echo
echo "## P5 breadth: ad_ratio / advancing consumers in frontend (non-test)"
grep -rn -E "ad_ratio|advanc|declin" frontend/src $FE | grep -v __tests__ | grep -v '\.test\.'
