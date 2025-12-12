#!/bin/bash

# 1. Define where the inputs are and where the output goes
PROTO_DIR=./protos
OUT_DIR=./services/generated

# 2. Create the output directory if it doesn't exist (safety check)
mkdir -p $OUT_DIR
touch $OUT_DIR/__init__.py

# 3. Run the Python gRPC Compiler
# -I: Where to look for .proto files (Include path)
# --python_out: Where to save standard message code (data classes)
# --grpc_python_out: Where to save service server/client code (RPCs)
# $PROTO_DIR/*.proto: Process ALL files in the directory

echo "Compiling Proto files..."
python3 -m grpc_tools.protoc \
    -I $PROTO_DIR \
    --python_out=$OUT_DIR \
    --grpc_python_out=$OUT_DIR \
    $PROTO_DIR/*.proto

# 4. Success Message
if [ $? -eq 0 ]; then
    echo "✅ Success! Python code generated in $OUT_DIR"
else
    echo "❌ Compilation Failed."
    exit 1
fi