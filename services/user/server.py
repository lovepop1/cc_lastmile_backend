import sys
import os
import grpc
from concurrent import futures
import logging

# --- PATH SETUP ---
# 1. Get the absolute path to the project root
current_dir = os.path.dirname(os.path.abspath(__file__)) # services/user
project_root = os.path.dirname(os.path.dirname(current_dir)) # LastMile/

# 2. Add Project Root (So we can import services.common)
sys.path.append(project_root)

# 3. CRITICAL FIX: Add 'generated' folder to path
# This allows user_pb2.py to find common_pb2.py
sys.path.append(os.path.join(project_root, "services", "generated"))
# ------------------

from services.generated import user_pb2, user_pb2_grpc, common_pb2
from services.common.db import DBConnection
from services.common.jwt_util import hash_password, verify_password, generate_token, decode_token

# ... rest of the file remains the same ...

# Configure Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("UserService")

class UserService(user_pb2_grpc.UserServiceServicer):
    
    def __init__(self):
        # Connect specifically to the User Database
        self.db = DBConnection(db_name="user_db")

    # ------------------------------------------------
    # 1. REGISTER
    # ------------------------------------------------
    def Register(self, request, context):
        logger.info(f"Received Register request for email: {request.email}")
        
        # A. Hash the password
        hashed_pw = hash_password(request.password)
        
        # B. Map Enum to String for DB
        role_str = "RIDER" if request.role == common_pb2.RIDER else "DRIVER"
        
        try:
            # C. Insert into DB
            query = """
                INSERT INTO users (name, email, password_hash, phone, role)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id;
            """
            result = self.db.execute_query(
                query, 
                (request.name, request.email, hashed_pw, request.phone, role_str),
                fetch_one=True,
                commit=True
            )
            
            return user_pb2.RegisterResponse(
                user_id=str(result['id']), 
                success=True
            )
            
        except Exception as e:
            logger.error(f"Registration failed: {e}")
            # In production, check for "UniqueConstraint" error on email
            return user_pb2.RegisterResponse(success=False)

    # ------------------------------------------------
    # 2. LOGIN (DEBUG VERSION)
    # ------------------------------------------------
    def Login(self, request, context):
        logger.info(f"Login attempt for: {request.email}")
        
        try:
            # DEBUG: Print connection details
            print(f"DEBUG: Connecting to DB host={self.db.host} port={self.db.port} user={self.db.user}", flush=True)

            # A. Fetch user by email
            user = self.db.execute_query(
                "SELECT * FROM users WHERE email = %s", 
                (request.email,), 
                fetch_one=True
            )
            
            print(f"DEBUG: DB Query finished. User found? {user is not None}", flush=True)

            if not user:
                context.set_code(grpc.StatusCode.UNAUTHENTICATED)
                context.set_details('User not found')
                return user_pb2.LoginResponse()

            # B. Verify Password
            print("DEBUG: Verifying password...", flush=True)
            if verify_password(request.password, user['password_hash']):
                # C. Generate Token
                token = generate_token(str(user['id']), user['role'])
                
                # Map DB Role string to Proto Enum
                role_enum = common_pb2.RIDER if user['role'] == "RIDER" else common_pb2.DRIVER
                
                return user_pb2.LoginResponse(
                    token=token,
                    user_id=str(user['id']),
                    role=role_enum
                )
            else:
                context.set_code(grpc.StatusCode.UNAUTHENTICATED)
                context.set_details('Invalid Password')
                return user_pb2.LoginResponse()

        except Exception as e:
            # THIS IS THE CRITICAL PART: Print the actual error!
            import traceback
            print(f"❌ CRITICAL ERROR IN LOGIN:", flush=True)
            traceback.print_exc() 
            
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details(f"Internal Error: {e}")
            return user_pb2.LoginResponse()

    # ------------------------------------------------
    # 3. GET USER (Fetch Profile)
    # ------------------------------------------------
    def GetUser(self, request, context):
        user = self.db.execute_query(
            "SELECT id, name, email, phone, role FROM users WHERE id = %s",
            (request.user_id,),
            fetch_one=True
        )
        
        if user:
            role_enum = common_pb2.RIDER if user['role'] == "RIDER" else common_pb2.DRIVER
            return user_pb2.GetUserResponse(
                id=str(user['id']),
                name=user['name'],
                email=user['email'],
                phone=user['phone'],
                role=role_enum
            )
        else:
            context.set_code(grpc.StatusCode.NOT_FOUND)
            context.set_details('User not found')
            return user_pb2.GetUserResponse()

    # ------------------------------------------------
    # 4. VALIDATE TOKEN (For Internal Checks)
    # ------------------------------------------------
    def ValidateToken(self, request, context):
        payload = decode_token(request.token)
        if payload:
            role_enum = common_pb2.RIDER if payload['role'] == "RIDER" else common_pb2.DRIVER
            return user_pb2.TokenResponse(
                valid=True,
                user_id=payload['sub'],
                role=role_enum
            )
        else:
            return user_pb2.TokenResponse(valid=False)

# ------------------------------------------------
# SERVER BOILERPLATE
# ------------------------------------------------
def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    user_pb2_grpc.add_UserServiceServicer_to_server(UserService(), server)
    
    # Listen on Port 50051
    port = "50051"
    server.add_insecure_port(f'[::]:{port}')
    logger.info(f"✅ User Service started on port {port}")
    server.start()
    server.wait_for_termination()

if __name__ == '__main__':
    serve()