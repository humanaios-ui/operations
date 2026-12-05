#!/usr/bin/env bash
# PR-Agent reviewer: one GPT model on Azure OpenAI, on the Microsoft for
# Startups credit. Night runs this once in Azure Cloud Shell (Bash).
# Night said yes 2026-11-29: $25 (budget alert, not a hard stop), off 2026-12-30.
#
# Makes, inside the existing resource group haios-credits-dec2026:
#   - Azure OpenAI account haios-prreview-<first 8 of subscription id>
#   - one deployment named pr-review (first model in MODELS that deploys)
#   - a $25 monthly budget alert on resources tagged task=pr-agent-reviewer
# Prints the one value Night pastes into GitHub: AZURE_OPENAI_KEY.
# Deleting the resource group on Dec 30 removes all of it.
set -euo pipefail

RG=haios-credits-dec2026
LOC=eastus
SUB=$(az account show --query id -o tsv)
NAME="haios-prreview-${SUB:0:8}"
TAGS=(task=pr-agent-reviewer owner=claude purpose=non-claude-pr-review cap_usd=25 off_date=2026-12-30)
MODELS=(gpt-5.4 gpt-5.4-mini gpt-5.2)

echo "Subscription: $(az account show --query name -o tsv)"
if [ "$NAME" != "haios-prreview-f945ccaf" ]; then
  echo "STOP: this is not the subscription the workflow expects (f945ccaf...). Tell Claude: $NAME"
  exit 1
fi
az group show -n "$RG" -o none || { echo "STOP: resource group $RG not found. Tell Claude."; exit 1; }

if ! az cognitiveservices account show -n "$NAME" -g "$RG" -o none 2>/dev/null; then
  az cognitiveservices account create -n "$NAME" -g "$RG" -l "$LOC" \
    --kind OpenAI --sku S0 --custom-domain "$NAME" --tags "${TAGS[@]}" --yes -o none
fi

CHOSEN=""
for M in "${MODELS[@]}"; do
  V=$(az cognitiveservices account list-models -n "$NAME" -g "$RG" \
      --query "[?name=='$M' && format=='OpenAI' && skus[?name=='GlobalStandard']] | [0].version" -o tsv)
  [ -z "$V" ] && continue
  if az cognitiveservices account deployment create -g "$RG" -n "$NAME" \
       --deployment-name pr-review --model-name "$M" --model-version "$V" \
       --model-format OpenAI --sku-name GlobalStandard --sku-capacity 20 -o none; then
    CHOSEN="$M ($V)"; break
  fi
done
[ -z "$CHOSEN" ] && { echo "STOP: none of ${MODELS[*]} could be deployed in $LOC. Tell Claude."; exit 1; }

cat > /tmp/pr-agent-budget.json <<'JSON'
{"properties":{"category":"Cost","amount":25,"timeGrain":"Monthly",
"timePeriod":{"startDate":"2026-11-01T00:00:00Z","endDate":"2027-01-31T00:00:00Z"},
"filter":{"tags":{"name":"task","operator":"In","values":["pr-agent-reviewer"]}},
"notifications":{
"actual50":{"enabled":true,"operator":"GreaterThanOrEqualTo","threshold":50,"thresholdType":"Actual","contactRoles":["Owner"]},
"actual100":{"enabled":true,"operator":"GreaterThanOrEqualTo","threshold":100,"thresholdType":"Actual","contactRoles":["Owner"]}}}}
JSON
az rest --method put \
  --url "https://management.azure.com/subscriptions/$SUB/resourceGroups/$RG/providers/Microsoft.Consumption/budgets/haios-pr-agent-25?api-version=2023-05-01" \
  --body @/tmp/pr-agent-budget.json -o none || { echo "STOP: the \$25 budget alert was not made, so no key is printed. Tell Claude this line only."; exit 1; }

KEY=$(az cognitiveservices account keys list -g "$RG" -n "$NAME" --query key1 -o tsv)
echo
echo "Model deployed: $CHOSEN"
echo "Paste this ONLY into GitHub > operations > Settings > Secrets and variables > Actions > New repository secret."
echo "Never paste it into a chat, an AI, an issue or a comment."
echo "  Name:  AZURE_OPENAI_KEY"
echo "  Value: $KEY"
