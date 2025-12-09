# Python HTTP/HTTPS Server with GUI

A simple yet powerful HTTP/HTTPS server with an intuitive graphical user interface, allowing you to quickly serve files over a local network or the internet with just a few clicks.

![Screenshot](https://via.placeholder.com/800x500?text=Python+HTTP+HTTPS+Server+Screenshot)

## Features

- **Easy-to-use GUI** for managing the web server
- Support for both **HTTP and HTTPS** protocols
- **Directory browsing** to select which folder to serve
- **Custom host and port** configuration
- **Real-time logging** of server activity
- **Network interface selection** to serve on specific IP addresses
- **Self-signed certificate** generation for HTTPS
- **Cross-platform** - works on Windows, macOS, and Linux

## Requirements

- Python 3.6 or higher
- Required packages listed in `requirements.txt`

## Installation

1. Clone or download this repository
2. Install the required dependencies:
   ```
   pip install -r requirements.txt
   ```

## Usage

1. Run the server:
   ```
   python server.py
   ```

2. In the GUI:
   - Select the directory you want to serve
   - Choose the host (IP address) and port
   - Toggle HTTPS if needed (select certificate files or generate self-signed)
   - Click "Start Server"
   - Use "Open in Browser" to test the server

## Building an Executable

To create a standalone executable:

```
pip install pyinstaller
pyinstaller --onefile --windowed --icon=icon.ico server.py
```

The executable will be created in the `dist` folder.

## HTTPS Configuration

For HTTPS support, you can:
1. Use the built-in option to generate a self-signed certificate
2. Or provide your own certificate and key files

## License

This project is open source and available under the MIT License.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Author

Jean-Claude (.Com)

## Support

For support, please open an issue in the GitHub repository.
