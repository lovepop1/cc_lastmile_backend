import requests
import time
import threading

BASE_URL = "http://localhost:8000"
STATION_ID = "b1000000-0000-0000-0000-000000000001"

def spam_requests():
    while True:
        try:
            # We hit the trigger-match endpoint repeatedly
            requests.post(f"{BASE_URL}/debug/trigger-match?station_id={STATION_ID}")
        except:
            pass

def main():
    print("🔥 STARTING LOAD GENERATOR (Simulating 500 Riders)")
    print("-------------------------------------------------")
    print("Watch your HPA scale up in another terminal:")
    print("kubectl get hpa -n lastmile -w")
    print("-------------------------------------------------")
    
    threads = []
    # Launch 20 parallel threads to hammer the CPU
    for i in range(20):
        t = threading.Thread(target=spam_requests)
        t.daemon = True
        t.start()
        threads.append(t)
        print(f"🚀 Thread {i+1} started...")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Stopping Load Test")

if __name__ == "__main__":
    main()