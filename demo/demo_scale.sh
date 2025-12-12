#!/bin/bash

NAMESPACE="lastmile"
DEPLOYMENT="matching-service"

echo -e "\n📈 \033[1;36mSTARTING SCALING DEMO\033[0m"
echo "-------------------------------------"

# 1. Current Status
CURRENT=$(kubectl get deployment $DEPLOYMENT -n $NAMESPACE -o=jsonpath='{.spec.replicas}')
echo -e "Current Replicas: \033[1;33m$CURRENT\033[0m"

# 2. Scale Up
TARGET=5
echo -e "\n🚀 \033[1;32mSCALING UP TO $TARGET REPLICAS...\033[0m"
kubectl scale deployment $DEPLOYMENT --replicas=$TARGET -n $NAMESPACE

# 3. Watch it happen
echo "Watching Kubernetes spin up new pods..."
echo "(Press Ctrl+C to stop watching when all are Ready)"
echo "-------------------------------------"

kubectl get pods -n $NAMESPACE -l app=$DEPLOYMENT -w