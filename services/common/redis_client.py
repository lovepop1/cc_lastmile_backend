import os
import redis

def get_redis_client():
    # DEFAULT: Localhost (requires kubectl port-forward svc/lastmile-redis-master 6379:6379)
    host = os.getenv('REDIS_HOST', '127.0.0.1')
    port = int(os.getenv('REDIS_PORT', '6379'))
    
    try:
        client = redis.Redis(host=host, port=port, decode_responses=True)
        client.ping() # Test connection
        return client
    except redis.ConnectionError as e:
        print(f"❌ Redis Connection Failed: {e}")
        return None