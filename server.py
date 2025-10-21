import socket
import datetime
import os
import threading

# SERVER CONFIG
HOST = '127.0.0.1'
PORT = 8020
MAX_CLIENTS = 3
FILE_REPO = 'server_files'

if not os.path.exists(FILE_REPO):
    os.makedirs(FILE_REPO)
    # Create sample files
    with open(os.path.join(FILE_REPO, 'sample1.txt'), 'w') as f:
        f.write('Sample 1 content blah blah blah')
    with open(os.path.join(FILE_REPO, 'sample2.txt'), 'w') as f:
        f.write('Sample 2 content blah blah blah')


client_cache = {}
client_counter = 0
lock = threading.Lock() # to prevent race conditions when accessing the client cache

def handle_client(conn, client_name):
     # Handle individual clients in this thread
    
    while True:
        try:
            # receive message from client
            msg = conn.recv(4096).decode('utf-8')
            if not msg:
                break
            
            print(f"MESSAGE: {client_name}: {msg}")
            
            # Handle each command {exit, status, list, get}
            if msg.lower() == 'exit':
                conn.send("Exiting session".encode('utf-8'))
                break
            
            elif msg.lower() == 'status':
                status = f"------STATUS------\n"
                with lock:
                    # iterate through client cache and print each of their data in a readable format
                    for name, info in client_cache.items():
                        status += f"{name}:\n"
                        status += f"  Start: {info['start_time'].strftime('%Y-%m-%d %H:%M:%S')}\n"
                        if info['end_time']:
                            status += f"  End: {info['end_time'].strftime('%Y-%m-%d %H:%M:%S')}\n"
                        else:
                            status += "  Status: ACTIVE\n"
                status += "====================\n"
                conn.send(status.encode('utf-8'))
            
            elif msg.lower() == 'list':
                files = os.listdir(FILE_REPO)
                file_list = "Files: " + ", ".join(files) if files else "No files"
                conn.send(file_list.encode('utf-8'))
            
            elif msg.startswith('GET:'):
                filename = msg[4:].strip()
                filepath = os.path.join(FILE_REPO, filename)
                
                if os.path.exists(filepath) and os.path.isfile(filepath):
                    # Get file size
                    file_size = os.path.getsize(filepath)
                    
                    # Send file header with size
                    conn.send(f"FILE_START:{filename}:{file_size}".encode('utf-8'))
                    
                    # Wait for ready signal
                    ack = conn.recv(1024).decode('utf-8')
                    if ack == "READY":
                        # Send file in chunks
                        with open(filepath, 'rb') as f:
                            while True:
                                chunk = f.read(4096)
                                if not chunk:
                                    break
                                conn.send(chunk)
                        print(f"Sent file: {filename} ({file_size} bytes)")
                else:
                    conn.send("FILE_NOT_FOUND".encode('utf-8'))
            
            else:
                # Echo response with ACK appended to the end
                response = f"{msg} ACK"
                conn.send(response.encode('utf-8'))
        
        except Exception as e:
            print(f"[ERROR] {e}")
            break
    
    # Update end time
    with lock:
        client_cache[client_name]['end_time'] = datetime.datetime.now()
    
    conn.close()
    print(f"Disconnected: {client_name}")

# Create server socket
server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind((HOST, PORT))
server.listen(MAX_CLIENTS)

print(f"Server listening on PORT: {PORT}")
print(f"Max clients set to: {MAX_CLIENTS}")

try:
    while True:
        conn, _ = server.accept()
        
        # Check max clients
        with lock:
            active = sum(1 for c in client_cache.values() if c['end_time'] is None)
            
            if active >= MAX_CLIENTS:
                print(f"Rejected Max clients reached")
                conn.send("SERVER_FULL".encode('utf-8'))
                conn.close()
                continue
            
            # Assign client name
            client_counter += 1
            client_name = f"Client{client_counter:02d}"
            print(f"Connected: {client_name}")
            
            # Send name to client
            conn.send(client_name.encode('utf-8'))
            
            # Add to cache
            client_cache[client_name] = {
                'start_time': datetime.datetime.now(),
                'end_time': None
            }
        
        # Start thread for this client
        thread = threading.Thread(target=handle_client, args=(conn, client_name))
        thread.start()

except KeyboardInterrupt:
    print("\nShutting down...")
finally:
    server.close()