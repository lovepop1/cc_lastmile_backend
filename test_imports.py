import sys
import os

# 1. SETUP PYTHON PATH
# The generated files are in 'services/generated'. 
# We must add this folder to the system path so they can see each other.
generated_path = os.path.join(os.getcwd(), "services", "generated")
sys.path.append(generated_path)

print(f"🔍 Checking imports from: {generated_path}")

try:
    # 2. ATTEMPT IMPORTS
    # If these work, your API definitions are syntactically correct.
    import common_pb2
    import station_pb2
    import station_pb2_grpc
    import driver_pb2
    import driver_pb2_grpc
    import rider_pb2
    import rider_pb2_grpc
    
    # 3. SUCCESS
    print("\n✅ SUCCESS: All gRPC modules imported successfully.")
    print("   Phase 2 is Complete. You are ready to write logic.")

except ImportError as e:
    # 4. FAILURE
    print(f"\n❌ FAILURE: Could not import modules.")
    print(f"   Error: {e}")
    print("   Tip: Did you run ./codegen.sh?")