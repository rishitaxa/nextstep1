#!/bin/bash
# Health check for NextStep services
# Used by monitoring/uptime tools

set -euo pipefail

API_URL="${1:-http://localhost/api/v1/health}"
WEB_URL="${2:-http://localhost}"

check_service() {
    local name="$1"
    local url="$2"
    local expected="${3:-200}"
    
    if curl -sf -o /dev/null -w "%{http_code}" "$url" | grep -q "^${expected}$"; then
        echo "✅ $name: OK"
        return 0
    else
        echo "❌ $name: FAILED"
        return 1
    fi
}

echo "🔍 NextStep Health Check"
echo "========================"

# Check API health
check_service "API Health" "$API_URL"

# Check API readiness
check_service "API Ready" "${API_URL%/health}/ready"

# Check Web
check_service "Web" "$WEB_URL"

# Check database (via API ready)
# Check Redis (via API ready)

echo ""
echo "Done."