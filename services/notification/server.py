import sys
import os
import grpc
from concurrent import futures
import logging
import queue
import time
from datetime import datetime

# --- PATH SETUP ---
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.append(project_root)
sys.path.append(os.path.join(project_root, "services", "generated"))
# ------------------

from services.generated import notification_pb2, notification_pb2_grpc, common_pb2

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("NotificationService")

class NotificationService(notification_pb2_grpc.NotificationServiceServicer):
    
    def __init__(self):
        # Maps user_id -> Queue()
        # This acts as a temporary mailbox for connected users.
        self.active_subscriptions = {}

    # ------------------------------------------------
    # 1. SEND NOTIFICATION (Triggered by Matching Service)
    # ------------------------------------------------
    def SendNotification(self, request, context):
        user_id = request.user_id
        message_text = request.message
        
        logger.info(f"📨 Received alert for User {user_id}: {message_text}")
        
        # Check if user is currently listening
        if user_id in self.active_subscriptions:
            user_queue = self.active_subscriptions[user_id]
            
            # Create the Proto Message
            notification = notification_pb2.NotificationMessage(
                message=message_text,
                timestamp=datetime.now().isoformat()
            )
            
            # Put it in their mailbox
            user_queue.put(notification)
            return common_pb2.StatusResponse(success=True, message="Delivered to stream")
        else:
            # In a real app, we would save to DB here as "Unread Notification"
            logger.warning(f"User {user_id} is not connected. Dropping message.")
            return common_pb2.StatusResponse(success=False, message="User not connected")

    # ------------------------------------------------
    # 2. SUBSCRIBE (Frontend listens here)
    # ------------------------------------------------
    def Subscribe(self, request, context):
        user_id = request.user_id
        logger.info(f"🎧 User {user_id} Subscribed for updates")
        
        # Create a new mailbox for this user
        q = queue.Queue()
        self.active_subscriptions[user_id] = q
        
        try:
            # Keep the connection open indefinitely
            while context.is_active():
                try:
                    # Wait for a message (blocking for 1 second)
                    # We timeout every 1s to check if context.is_active() (client disconnected)
                    msg = q.get(timeout=1.0)
                    yield msg
                except queue.Empty:
                    # No new messages, loop again
                    continue
                except Exception as e:
                    logger.error(f"Stream error: {e}")
                    break
                    
        finally:
            # Clean up when client disconnects
            logger.info(f"User {user_id} Disconnected")
            if user_id in self.active_subscriptions:
                del self.active_subscriptions[user_id]

def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    notification_pb2_grpc.add_NotificationServiceServicer_to_server(NotificationService(), server)
    
    port = "50056"
    server.add_insecure_port(f'[::]:{port}')
    logger.info(f"✅ Notification Service started on port {port}")
    server.start()
    server.wait_for_termination()

if __name__ == '__main__':
    serve()