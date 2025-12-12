#!/bin/bash

# CONFIGURATION
URL="http://localhost:8000"
NAMESPACE="lastmile"
DEPLOYMENT="user-service"

echo -e "\n🧪 \033[1;36mSTARTING RESILIENCE TEST\033[0m"
echo "-------------------------------------"

# 1. Check Health (Before Crash)
echo -n "Checking System Health... "
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" $URL/)
if [ "$HTTP_CODE" == "200" ]; then
    echo -e "\033[1;32mONLINE ✅\033[0m"
else
    echo -e "\033[1;31mOFFLINE ❌\033[0m"
    exit 1
fi

# 2. Simulate Failure (Kill the Pod)
echo -e "\n🔫 \033[1;31mSIMULATING FAILURE: Deleting User Service Pod...\033[0m"
POD_NAME=$(kubectl get pods -n $NAMESPACE -l app=$DEPLOYMENT -o jsonpath="{.items[0].metadata.name}")
kubectl delete pod $POD_NAME -n $NAMESPACE --wait=false
echo "Pod $POD_NAME deleted."

# 3. Watch Recovery
echo -e "\n🚑 \033[1;33mWAITING FOR SELF-HEALING...\033[0m"
START_TIME=$(date +%s)

while true; do
    # Try to access the API
    HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" $URL/ 2>/dev/null)
    
    if [ "$HTTP_CODE" == "200" ]; then
        END_TIME=$(date +%s)
        DURATION=$((END_TIME - START_TIME))
        echo -e "\n\033[1;32m🎉 SYSTEM RECOVERED in ${DURATION} seconds!\033[0m"
        
        # Show the new pod name to prove it's different
        NEW_POD=$(kubectl get pods -n $NAMESPACE -l app=$DEPLOYMENT -o jsonpath="{.items[0].metadata.name}")
        echo "Old Pod: $POD_NAME"
        echo "New Pod: $NEW_POD"
        break
    else
        echo -n "."
        sleep 1
    fi
done