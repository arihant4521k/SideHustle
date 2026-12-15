# Small Upload Server

A lightweight, password-protected file upload server built with **Python and Flask**, allowing users to receive files remotely through a publicly accessible HTTPS link.

The project uses **Cloudflare Tunnel (`cloudflared`)** to expose a locally running upload server to the internet without requiring manual router port forwarding or a public IP address.

It includes platform-specific launchers for Windows, Linux, and macOS to simplify installation and startup.

## Features

- **Simple file uploads:** Receive files through a web-based upload interface.
- **Password protection:** Restrict access to the upload server using a configurable password.
- **Public HTTPS access:** Expose the local server using a Cloudflare Quick Tunnel.
- **Cross-platform support:** Launchers available for Windows, Linux, and macOS.
- **Automatic dependency handling:** Checks for Python and Cloudflared and installs Flask when missing.
- **Single-point password configuration:** Configure the password in the launcher rather than maintaining separate settings.
- **Easy startup:** Start the server and tunnel with a single launcher.
- **No manual port forwarding:** Cloudflare Tunnel provides public access to the local server.

## Project Structure

```text
Small-Upload-Server/
│
├── upload_server.py
│
├── start_upload.bat
│
├── start_upload.sh
│
└── Small Upload Server Setup Guide.docx
```

| File | Description |
|---|---|
| `upload_server.py` | Python Flask application responsible for handling file uploads. |
| `start_upload.bat` | Windows launcher for starting the upload server and Cloudflare Tunnel. |
| `start_upload.sh` | Linux/macOS launcher for starting the upload server and Cloudflare Tunnel. |
| `Small Upload Server Setup Guide.docx` | Detailed installation and usage guide for all supported platforms. |

## Requirements

The following software is required:

- Python 3
- pip (Python package installer)
- Cloudflare Tunnel (`cloudflared`)
- Internet connection

**Note:** Flask is installed automatically by the launchers if it is missing.

## Installation and Setup

### 1. Download the Project

Download or clone the project files and place them in the same directory.

Make sure the following files are present:

```text
upload_server.py
start_upload.bat
start_upload.sh
```

### 2. Configure the Password

Open the appropriate launcher in a text editor.

Find the following configuration:

```text
change-this-password
```

Replace it with your own strong password.

**Important:** The launcher supplies the password to `upload_server.py`, so you only need to configure it in one place.

If `upload_server.py` is executed manually without the launcher, it falls back to the default password:

```text
change-this-password
```

Always change the default password before exposing the server to the internet.

## Running on Windows

1. Make sure Python and Cloudflared are installed.
2. Open `start_upload.bat` using Notepad.
3. Replace `change-this-password` with your own password.
4. Save the file.
5. Double-click `start_upload.bat`.

The launcher checks the required dependencies, installs Flask if necessary, and starts the Python server and Cloudflare Tunnel.

Once the tunnel starts, the terminal displays a public HTTPS address similar to:

```text
https://example-name.trycloudflare.com
```

Share this URL with the intended users so they can access the upload server.

## Running on Linux

Make the launcher executable:

```bash
chmod +x start_upload.sh
```

Configure the password inside the script and run:

```bash
./start_upload.sh
```

The launcher checks the dependencies, installs Flask if necessary, and starts the upload server and tunnel.

## Running on macOS

The Linux/macOS launcher also supports macOS.

1. Open `start_upload.sh`.
2. Configure your password.
3. Make the script executable:

```bash
chmod +x start_upload.sh
```

4. Run:

```bash
./start_upload.sh
```

### macOS Port Conflict

On macOS, port `5000` may already be occupied by AirPlay Receiver.

If the upload server fails to start because port 5000 is unavailable:

- Open `upload_server.py`.
- Change port `5000` to `5050`.
- Make the corresponding port change in `start_upload.sh`.
- Save the files and restart the launcher.

Ensure the port configuration matches between the server and launcher.

## How It Works

The project uses three main components:

| Component | Responsibility |
|---|---|
| Python | Runs the upload server. |
| Flask | Handles HTTP requests and file uploads. |
| Cloudflare Tunnel | Creates a publicly accessible HTTPS endpoint for the local server. |

### Execution Flow

```text
User starts launcher
        |
        v
Check Python and Cloudflared
        |
        v
Install Flask if missing
        |
        v
Start Flask Upload Server
        |
        v
Start Cloudflare Tunnel
        |
        v
Generate Public HTTPS URL
        |
        v
Share URL with Users
        |
        v
Users Access Upload Interface
        |
        v
Password Authentication
        |
        v
Upload Files to Local Server
```

## Accessing the Upload Server

After successful startup, Cloudflared generates a temporary public HTTPS URL.

Example:

```text
https://example-name.trycloudflare.com
```

Open this URL in a browser to access the upload interface.

Users must provide the configured password to access the protected upload functionality.

**Important:** Keep the launcher terminal running while the server is in use. Closing the processes stops the local server and tunnel.

## Temporary vs. Permanent URLs

The default setup uses a Cloudflare Quick Tunnel.

**Temporary URL:**
- Generated automatically when the launcher starts.
- Does not require manual DNS configuration.
- Suitable for temporary file sharing and testing.
- The URL can change when a new tunnel is created.

**Permanent URL:**
- Requires additional Cloudflare configuration.
- Can be configured using a domain managed through Cloudflare.
- Suitable for longer-term access.

The included setup guide explains the permanent-link option.

## Security Considerations

Since the project exposes a local file upload service to the public internet, follow these precautions:

1. Replace the default password before starting the server.
2. Share the public URL and password only with trusted users.
3. Avoid uploading or exposing confidential files unnecessarily.
4. Do not publish your configured password in a public repository.
5. Keep Python and Flask dependencies updated.
6. Stop the launcher when the upload server is no longer needed.
7. Review uploaded files before opening them, especially files received from unknown users.

**Note:** HTTPS protects traffic between the browser and the tunnel endpoint, but it does not automatically guarantee secure file storage or eliminate application-level vulnerabilities.

## Troubleshooting

| Problem | Possible Solution |
|---|---|
| Python not found | Install Python 3 and ensure it is available in the system PATH. |
| Cloudflared not found | Install Cloudflared and ensure it is available in the system PATH. |
| Flask missing | Run the launcher again so it can install Flask. |
| Server fails to start | Check whether the configured port is already in use. |
| macOS port 5000 conflict | Change port 5000 to 5050 in both the server and launcher. |
| Public URL not generated | Check your internet connection and Cloudflared installation. |
| Upload access denied | Verify that the correct password is being used. |
| Tunnel stops working | Restart the launcher to start the server and create a new tunnel. |

## Documentation

For detailed setup instructions, refer to:

**`Small Upload Server Setup Guide.docx`**

The guide covers:

- Windows, Linux, and macOS prerequisites.
- Complete Python server setup.
- Windows batch launcher configuration.
- Linux/macOS shell launcher configuration.
- Step-by-step startup instructions.
- Manual execution instructions.
- Temporary and permanent public URL options.
- Security recommendations.
- Troubleshooting steps.

## Testing Status

The following checks were performed during development:

- Python script syntax validation.
- Shell script syntax validation.
- Word guide rendered and checked for page layout.
- Guide generated as a four-page Word document.

**Testing limitations:**

The actual upload server and Cloudflare Tunnel were not executed during testing. End-to-end upload functionality, live tunnel connectivity, and cross-platform runtime behavior have therefore not been independently verified.

## Future Improvements

Potential enhancements include:

- Displaying a list of received files.
- Showing upload progress.
- Supporting multiple file uploads.
- Adding configurable file size limits.
- Adding upload history and timestamps.
- Providing a file management interface.
- Supporting configurable upload directories.

## License

Choose and add an appropriate open-source license before publishing this project publicly.

---

**Built with Python, Flask, and Cloudflare Tunnel.**

A simple cross-platform solution for securely receiving files through a publicly accessible HTTPS link.