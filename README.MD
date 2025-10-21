# TCP Client-Server Chat Application

A multi-threaded TCP socket-based client-server application supporting concurrent connections, message exchange, and binary file transfer.

## Features

- **Multi-threaded Server**: Handles up to 3 concurrent client connections
- **Automatic Client Naming**: Clients assigned incremental names (Client01, Client02, etc.)
- **Message Echo**: Server echoes all messages with "ACK" acknowledgment
- **Session Cache**: In-memory tracking of all client connections with timestamps
- **File Repository**: Server maintains downloadable files
- **Binary File Transfer**: Stream any file type from server to clients
- **Graceful Disconnect**: Clean connection termination and resource cleanup

## Architecture

### Protocol Stack
- **Transport**: TCP (SOCK_STREAM)
- **Address Family**: IPv4 (AF_INET)
- **Concurrency**: Thread-per-connection model
- **Encoding**: UTF-8 for text, binary for files

### Server Design
```
Main Thread               Worker Threads (1 per client)
    |                              |
accept() -----> spawn Thread() --> handle_client()
    |                              |
    |                         recv()/send()
    |                              |
    v                              v
client_cache              File I/O operations
(protected by Lock)
```

### Client Design
```
Connect → Receive Name → Command Loop → Disconnect
                              |
                    ┌─────────┼─────────┐
                    |         |         |
                 message    status    get file
                    |         |         |
                 send()    recv()   file protocol
```

## Commands

| Command | Description |
|---------|-------------|
| `<message>` | Send message to server (echoed with ACK) |
| `status` | Display server cache (all clients + timestamps) |
| `list` | Show available files in server repository |
| `get <filename>` | Download file from server |
| `exit` | Disconnect from server |

## File Transfer Protocol

1. **Request**: Client sends `GET:filename`
2. **Header**: Server responds `FILE_START:filename:size`
3. **Sync**: Client sends `READY`
4. **Stream**: Server sends file in 4096-byte chunks
5. **Reconstruct**: Client writes chunks to disk




### Start Server
```bash
python Server.py
```
Server starts on `127.0.0.1:5555` and creates `server_files/` directory with sample files.

### Start Client
```bash
python Client.py
```
Client connects and receives assigned name. Multiple clients can run simultaneously.

### Example Session
```
Client01> Hello Server
Hello Server ACK

Client01> status

=== STATUS ===
Client01:
  Start: 2025-10-20 14:30:00
  Status: ACTIVE
====================

Client01> list
Files: sample1.txt, sample2.txt

Client01> get sample1.txt
Downloading sample1.txt (23 bytes)...
Downloaded to client_downloads/sample1.txt

Client01> exit
Exiting session
Disconnected
```



### Concurrency Model
- Main thread accepts connections in infinite loop
- Each client handled by dedicated worker thread
- Lock prevents race conditions on shared data

### Error Handling
- Server full: Rejects connection with "SERVER_FULL" message
- File not found: Returns "FILE_NOT_FOUND" error
- Connection loss: Thread cleanup and cache update

## Limitations

- No authentication or encryption
- In-memory cache (lost on server restart)
- No message persistence
- Single server instance only
- IPv4 only

