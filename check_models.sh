#!/bin/bash
MODELS=(
  "gpt-4o"
  "gpt-4o-mini"
  "gpt-4.1"
  "gpt-4.1-mini"
  "mistral-small"
  "mistral-large"
  "meta-llama-3.3-70b-instruct"
  "meta-llama-3.1-8b-instruct"
  "phi-4"
  "phi-4-mini"
  "ai21-jamba-1.5-mini"
)

echo "checking github models rate limits..."
echo "-------------------------------------"

for model in "${MODELS[@]}"; do
  response=$(curl -s -i \
    -X POST "https://models.inference.ai.azure.com/chat/completions" \
    -H "Authorization: Bearer $GITHUB_TOKEN" \
    -H "Content-Type: application/json" \
    -d "{\"model\": \"$model\", \"messages\": [{\"role\": \"user\", \"content\": \"hi\"}], \"max_tokens\": 1}")

  status=$(echo "$response" | grep "^HTTP" | awk '{print $2}')
  remaining=$(echo "$response" | grep -i "x-ratelimit-remaining-requests" | awk '{print $2}' | tr -d '\r')
  reset=$(echo "$response" | grep -i "x-ratelimit-reset-requests" | awk '{print $2}' | tr -d '\r')

  if [ "$status" = "200" ]; then
    echo "✓ $model  |  remaining: ${remaining:-?}  |  reset: ${reset:-?}"
  elif [ "$status" = "429" ]; then
    retry=$(echo "$response" | grep -i "retry-after:" | awk '{print $2}' | tr -d '\r')
    echo "✗ $model  |  rate limited  |  retry-after: ${retry}s"
  elif [ "$status" = "400" ]; then
    echo "- $model  |  model not found"
  else
    echo "? $model  |  status: $status"
  fi
done
