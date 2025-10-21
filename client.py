import socket
import os

# CLIENT CONFIG
HOST = '127.0.0.1'
PORT = 8020
DOWNLOAD_FOLDER = 'client_downloads'

# Make download folder on startup
if not os.path.exists(DOWNLOAD_FOLDER):
    os.makedirs(DOWNLOAD_FOLDER)

# Connect to server
client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

try:
    client.connect((HOST, PORT))
    
    # Receive assigned name from the server (eg. "Client01")
    response = client.recv(1024).decode('utf-8')
    
    if response == "SERVER_FULL":
        print("RESPONSE: Server is full. Try again later.")
        client.close()
        exit()
    
    client_name = response
    print(f"Connected to the server as {client_name}")
    print("\nCommands: status, list, get <filename>, exit, or any message\n")
    
    # Main loop
    while True:
        msg = input(f"{client_name}> ")
        
        if not msg.strip():
            continue
        
        # Handle file download - convert to GET: format
        if msg.lower().startswith('get '):
            filename = msg[4:].strip()
            client.send(f"GET:{filename}".encode('utf-8'))
            
            response = client.recv(1024).decode('utf-8')
            
            if response == "FILE_NOT_FOUND":
                print(f"RESPONSE: File '{filename}' not found on server")
            elif response.startswith('FILE_START:'):
                # Parse header: FILE_START:filename:size
                parts = response.split(':')
                file_size = int(parts[2])
                
                print(f"Downloading {filename} ({file_size} bytes)...")
                
                # Send ready signal
                client.send("READY".encode('utf-8'))
                
                # Receive file
                filepath = os.path.join(DOWNLOAD_FOLDER, filename)
                bytes_received = 0
                
                with open(filepath, 'wb') as f:
                    while bytes_received < file_size:
                        chunk = client.recv(4096)
                        if not chunk:
                            break
                        f.write(chunk)
                        bytes_received += len(chunk)
                
                print(f"Downloaded to {filepath}")
            else:
                print(f"{response}")
            continue
        
        # Send message
        client.send(msg.encode('utf-8'))
        
        # Handle exit
        if msg.lower() == 'exit':
            response = client.recv(4096).decode('utf-8')
            print(f"{response}")
            break
        
        # Receive response
        response = client.recv(4096).decode('utf-8')
        print(f"{response}")

except Exception as e:
    print(f"ERROR {e}")

finally:
    client.close()
    print("Disconnected")