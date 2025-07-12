# BAM MCP Server

A Model Context Protocol (MCP) server for managing work orders and scheduling from BAM Barrister.

## Features

- **Web Automation**: Automated login to BAM Barrister system
- **Work Order Management**: Fetch and parse work orders from the BAM system
- **Intelligent Scheduling**: Create optimized schedules based on priority and due dates
- **MCP Integration**: Fully compatible with MCP clients like Claude Desktop
- **Flexible Configuration**: Environment-based configuration for credentials and settings

## Installation

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd bam-mcp-server
   ```

2. **Create a virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -e .
   ```

4. **Install Chrome WebDriver:**
   ```bash
   # On Ubuntu/Debian
   sudo apt-get install chromium-chromedriver
   
   # On macOS
   brew install chromedriver
   
   # On Windows
   # Download from https://chromedriver.chromium.org/
   ```

## Configuration

Create a `.env` file in the project root:

```env
BAM_USERNAME=your_username
BAM_PASSWORD=your_password
BAM_URL=https://bam.barrister.com/technician
HEADLESS=true
```

## Usage

### As an MCP Server

1. **Start the server:**
   ```bash
   python -m bam_mcp_server.server
   ```

2. **Configure Claude Desktop** (add to `claude_desktop_config.json`):
   ```json
   {
     "mcpServers": {
       "bam-mcp-server": {
         "command": "python",
         "args": ["-m", "bam_mcp_server.server"],
         "cwd": "/path/to/bam-mcp-server"
       }
     }
   }
   ```

### Available Tools

The MCP server provides the following tools:

#### 1. `login_to_bam`
Login to the BAM Barrister system.

**Parameters:** None

**Example:**
```json
{
  "name": "login_to_bam",
  "arguments": {}
}
```

#### 2. `fetch_work_orders`
Fetch work orders from BAM Barrister.

**Parameters:** None

**Example:**
```json
{
  "name": "fetch_work_orders",
  "arguments": {}
}
```

#### 3. `build_schedule`
Build a schedule for work orders.

**Parameters:**
- `start_date` (string): Start date in YYYY-MM-DD format
- `end_date` (string): End date in YYYY-MM-DD format
- `max_hours_per_day` (number, optional): Maximum hours per day (default: 8.0)

**Example:**
```json
{
  "name": "build_schedule",
  "arguments": {
    "start_date": "2024-01-15",
    "end_date": "2024-01-26",
    "max_hours_per_day": 8.0
  }
}
```

#### 4. `get_schedule_summary`
Get a summary of the current schedule.

**Parameters:** None

**Example:**
```json
{
  "name": "get_schedule_summary",
  "arguments": {}
}
```

#### 5. `get_work_orders`
Get the list of fetched work orders.

**Parameters:** None

**Example:**
```json
{
  "name": "get_work_orders",
  "arguments": {}
}
```

### Available Resources

The MCP server provides the following resources:

#### 1. `bam://work-orders`
Access to the complete list of work orders in JSON format.

#### 2. `bam://schedule`
Access to the current schedule in JSON format.

## Workflow

1. **Login** to BAM Barrister using `login_to_bam`
2. **Fetch Work Orders** using `fetch_work_orders`
3. **Build Schedule** using `build_schedule` with your desired date range
4. **Review Schedule** using `get_schedule_summary` or by accessing the `bam://schedule` resource

## Data Models

### Work Order
```json
{
  "id": "WO001",
  "title": "HVAC System Maintenance",
  "description": "Routine maintenance on HVAC system",
  "priority": "high",
  "status": "pending",
  "assigned_to": "John Doe",
  "due_date": "2024-01-20T00:00:00",
  "created_date": "2024-01-15T10:30:00",
  "location": "Building A, Floor 2",
  "customer": "ABC Corp",
  "estimated_hours": 4.0
}
```

### Schedule
```json
{
  "date": "2024-01-16T00:00:00",
  "work_orders": [...],
  "total_hours": 6.5,
  "availability_hours": 8.0
}
```

## Scheduling Algorithm

The scheduler uses the following logic:

1. **Priority-based sorting**: Work orders are sorted by priority (high, medium, low) and due date urgency
2. **Capacity-aware assignment**: Work orders are assigned to days based on available capacity
3. **Due date compliance**: The scheduler attempts to complete work orders before their due dates
4. **Load balancing**: Overtime is allowed up to 20% if necessary

## Error Handling

The server includes comprehensive error handling:

- **Web scraping errors**: Graceful handling of login failures and page parsing issues
- **Sample data fallback**: If real data cannot be fetched, sample work orders are provided
- **Logging**: Detailed logging for debugging and monitoring

## Testing

The server includes sample data for testing when the actual BAM system is not available:

- 5 sample work orders with varying priorities and due dates
- Realistic data including locations, customers, and time estimates

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `BAM_USERNAME` | BAM Barrister username | Required |
| `BAM_PASSWORD` | BAM Barrister password | Required |
| `BAM_URL` | BAM Barrister base URL | `https://bam.barrister.com/technician` |
| `HEADLESS` | Run browser in headless mode | `true` |

## Troubleshooting

### Common Issues

1. **ChromeDriver not found**
   - Ensure ChromeDriver is installed and in PATH
   - Check that Chrome/Chromium is installed

2. **Login failures**
   - Verify credentials in `.env` file
   - Check if the BAM URL is correct
   - Ensure the website structure hasn't changed

3. **No work orders found**
   - The server will provide sample data for testing
   - Check the web scraping selectors if the site structure changed

### Debugging

Enable debug logging by modifying the logging level in `server.py`:

```python
logging.basicConfig(level=logging.DEBUG)
```

## Security

- Credentials are stored in environment variables
- Web automation runs in a sandboxed browser environment
- No sensitive data is logged or exposed

## License

This project is licensed under the MIT License.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## Support

For issues and questions, please create an issue in the repository.