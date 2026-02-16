# Quick Start Guide

Get started with the domain-agnostic content analyzer in under 5 minutes!

## Option 1: Web Interface (Recommended)

The easiest way to test the system is with the Streamlit web interface.

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Get OpenAI API Key

Get your API key from [platform.openai.com/api-keys](https://platform.openai.com/api-keys)

### 3. Launch the App

```bash
streamlit run app.py
```

This will open a browser window at `http://localhost:8501`

### 4. Use the Interface

1. **Select a domain** from the sidebar (Healthcare, E-commerce, Real Estate, or Education)
2. **Enter your OpenAI API key** in the sidebar
3. **Paste content** in the text area
4. **Click "Analyze Content"** and wait for results

### What You'll See

The app shows 4 analysis tabs:

- **Entity Coverage** - Which domain-specific entities are mentioned
- **Topic Completeness** - How comprehensively topics are covered
- **Answer Density** - Which questions the content answers
- **Citation Readiness** - Sections optimized for AI citation

Plus an **Overall Quality Score** showing if content is publish-ready.

## Example Content to Test

### E-Commerce Product
```
This Nike Air Max sneaker features a breathable mesh upper,
cushioned midsole, and durable rubber outsole. Available in
sizes 7-13. Price: $129.99. Free shipping on orders over $50.
30-day return policy. Energy Star certified.
```

### Real Estate Listing
```
Beautiful 3 bedroom, 2 bathroom single-family home in the
award-winning Springfield School District. 1,850 sq ft on
0.25 acres. Recently updated kitchen with granite countertops
and stainless steel appliances. $425,000. HOA fees: $50/month.
Property taxes: $6,200/year.
```

## Troubleshooting

### "OpenAI API key not found"
- Make sure you entered your API key in the sidebar
- Or set environment variable: `export OPENAI_API_KEY="sk-..."`

### Streamlit won't start
- Install dependencies: `pip install -r requirements.txt`
- Check Python version: `python --version` (need 3.8+)
- Try: `python3 -m streamlit run app.py`

## Next Steps

1. **Create custom domain config** - See [CONFIG_GUIDE.md](docs/CONFIG_GUIDE.md)
2. **Integrate with your app** - Use Python API or SQL functions

## Support

- 📖 [Full Documentation](README.md)
- ⚙️ [Configuration Guide](docs/CONFIG_GUIDE.md)
