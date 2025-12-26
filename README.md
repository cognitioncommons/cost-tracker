# Cost Tracker

Track LLM API costs across providers with budget alerts.

## Features

- **Multi-provider support**: Track costs for OpenAI, Anthropic, Google, Mistral, Cohere, and Meta models
- **Up-to-date pricing**: Current rates for GPT-4o, Claude 3.5, Gemini 2.0, and more
- **Project organization**: Group costs by project or custom tags
- **Budget management**: Set budgets with warning (80%) and critical (100%) alerts
- **Export capabilities**: Export data to CSV or JSON for accounting
- **SQLite storage**: Lightweight, local database for all cost data

## Installation

```bash
pip install cost-tracker
```

Or install from source:

```bash
git clone https://github.com/cognitioncommons/cost-tracker.git
cd cost-tracker
pip install -e .
```

## Quick Start

### Log an API call

```bash
# Basic usage
cost-tracker log gpt-4o 1000 500

# With project and tags
cost-tracker log claude-3-5-sonnet 2500 1200 --project myapp --tag production
```

### View cost reports

```bash
# Monthly report (default)
cost-tracker report

# Weekly report grouped by project
cost-tracker report --period week --group-by project

# Daily breakdown
cost-tracker report --period day --group-by model
```

### Manage budgets

```bash
# Set a monthly budget of $100
cost-tracker budget set 100

# Set a weekly budget with custom thresholds
cost-tracker budget set 50 --period week --warning 0.7 --critical 0.9

# Check budget status
cost-tracker budget status
```

### Export data

```bash
# Export to JSON (stdout)
cost-tracker export

# Export to CSV file
cost-tracker export --format csv -o costs.csv

# Export with filters
cost-tracker export --project myapp --start-date 2024-01-01
```

### View available models

```bash
# List all models
cost-tracker models

# Filter by provider
cost-tracker models --provider openai
```

### View history

```bash
# Show last 20 calls
cost-tracker history

# Show last 50 calls for a project
cost-tracker history -n 50 --project myapp
```

## Python API

```python
from cost_tracker import CostTracker, get_pricing

# Initialize tracker
tracker = CostTracker()

# Log an API call
call = tracker.log_call(
    model="gpt-4o",
    input_tokens=1000,
    output_tokens=500,
    project="myapp",
    tags=["production", "v2"],
)
print(f"Cost: ${call.cost:.6f}")

# Get pricing info
pricing = get_pricing("claude-3-5-sonnet")
cost = pricing.calculate_cost(input_tokens=2000, output_tokens=1000)
print(f"Estimated cost: ${cost:.4f}")

# Set a budget
tracker.set_budget(amount=100.0, period="month")

# Check budget status
status = tracker.get_budget_status()
print(f"Spent: ${status.spent:.2f} / ${status.budget.amount:.2f}")
print(f"Alert level: {status.alert_level.value}")

# Generate report
report = tracker.get_report(period="week", group_by="model")
print(f"Total cost this week: ${report['total_cost']:.2f}")

# Export data
csv_data = tracker.export_data(format="csv")
json_data = tracker.export_data(format="json", project="myapp")
```

## Supported Models

### OpenAI
- GPT-4o, GPT-4o Mini
- GPT-4 Turbo, GPT-4
- GPT-3.5 Turbo
- o1, o1-mini, o1-pro

### Anthropic
- Claude Opus 4, Claude Sonnet 4
- Claude 3.5 Sonnet, Claude 3.5 Haiku
- Claude 3 Opus, Claude 3 Sonnet, Claude 3 Haiku

### Google
- Gemini 2.0 Flash
- Gemini 1.5 Pro, Gemini 1.5 Flash
- Gemini 1.0 Pro

### Mistral
- Mistral Large, Mistral Medium, Mistral Small
- Codestral, Mixtral 8x7B

### Cohere
- Command R+, Command R

### Meta (via providers)
- Llama 3.1 405B, Llama 3.1 70B, Llama 3.1 8B

## Custom Models

Add custom models via Python:

```python
from cost_tracker import add_custom_model, Provider

add_custom_model(
    model_id="my-custom-model",
    provider=Provider.OPENAI,
    input_price_per_million=1.00,
    output_price_per_million=2.00,
    display_name="My Custom Model",
)
```

## Configuration

### Database Location

By default, the database is stored at `~/.cost_tracker/costs.db`. Override with:

```bash
# Via environment variable
export COST_TRACKER_DB=/path/to/costs.db
cost-tracker report

# Via command line
cost-tracker --db /path/to/costs.db report
```

## Budget Alerts

When logging calls, the CLI automatically checks budget status:

- **Warning (80%)**: Yellow alert when approaching budget limit
- **Critical (100%)**: Red alert when budget is exceeded

Example output:
```
BUDGET WARNING: Approaching monthly budget limit.
Spent: $82.50 / $100.00 (82.5%)
```

## License

MIT License - see LICENSE file for details.
