# 🚀 Streamlit Web App

A simple, visual interface for testing the domain-agnostic content analyzer.

## Launch the App

```bash
streamlit run app.py
```

The app will automatically open in your browser at `http://localhost:8501`

## Features

### 📊 Visual Analytics Dashboard
- Real-time content analysis across 4 domains
- Interactive charts and metrics
- Color-coded results

### 🎯 What You Can Do

1. **Select Domain** - Choose from 4 pre-configured industries:
   - Healthcare (Addiction Treatment)
   - E-Commerce (Product Content)
   - Real Estate (Property Listings)
   - Education (Online Learning)

2. **Analyze Content** - Paste any content and see:
   - **Entity Coverage** - Which domain entities are mentioned
   - **Topic Completeness** - Coverage of expected topics
   - **Answer Density** - Questions answered by the content
   - **Citation Readiness** - AI-quotable sections

3. **Get Quality Score** - Overall assessment with publish-ready status

## Example Workflow

### Step 1: Start the App
```bash
streamlit run app.py
```

### Step 2: Configure
- Select domain (e.g., "E-Commerce Product Content")
- Enter your OpenAI API key

### Step 3: Analyze
Paste this example e-commerce content:
```
This Nike Air Max sneaker features a breathable mesh upper,
cushioned midsole, and durable rubber outsole. Available in
sizes 7-13. Price: $129.99. Free shipping on orders over $50.
30-day return policy. Energy Star certified.
```

### Step 4: View Results
The app will show:
- ✅ Entity Coverage: ~65% (Nike brand, pricing, certifications detected)
- ✅ Topic Completeness: ~45% (product info covered, shipping mentioned)
- ✅ Answer Density: ~40% (price and shipping questions answered)
- ✅ Citation Readiness: ~55% (pricing and features sections quotable)
- 🎯 Overall Score: ~51% (needs more detail to be publish-ready)

## Interface Layout

```
┌─────────────────────────────────────────────────────────────┐
│  🔍 Domain-Agnostic Content Analyzer                        │
├─────────────────────────────────────────────────────────────┤
│  Sidebar:                    Main Area:                      │
│  ┌─────────────────┐        ┌──────────────────────────┐   │
│  │ ⚙️ Configuration │        │ 📝 Content Input         │   │
│  │                 │        │ [Text Area]              │   │
│  │ Select Domain   │        │ [Analyze Button]         │   │
│  │ Enter API Key   │        └──────────────────────────┘   │
│  │                 │                                        │
│  │ Domain Info:    │        ┌──────────────────────────┐   │
│  │ - Entities: 26  │        │ 📊 Results Tabs          │   │
│  │ - Topics: 18    │        │ ├─ Entity Coverage       │   │
│  │ - Questions: 15 │        │ ├─ Topic Completeness    │   │
│  │                 │        │ ├─ Answer Density        │   │
│  │ Quality:        │        │ └─ Citation Readiness    │   │
│  │ - Publish: 0.7  │        └──────────────────────────┘   │
│  │ - Min Words: 300│                                        │
│  └─────────────────┘        ┌──────────────────────────┐   │
│                             │ 🎯 Overall Quality       │   │
│                             │ Score: 51%               │   │
│                             │ Status: Needs Work       │   │
│                             └──────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

## Tips for Best Results

### Content Length
- Minimum: 100 words
- Optimal: 300-1000 words
- More content = better analysis

### Domain Selection
Match your content to the right domain:
- Healthcare content → Addiction Treatment
- Product descriptions → E-Commerce
- Property listings → Real Estate
- Course descriptions → Education

### API Key
- Get free credits at platform.openai.com
- First analysis may take 1-2 minutes (generating embeddings)
- Subsequent analyses are much faster (uses cache)

## What Each Tab Shows

### 🏷️ Entity Coverage
Shows which domain-specific entities are mentioned:
- **Metrics**: Overall coverage %, entities present, entities missing
- **Categories**: Breakdown by entity type (brands, features, etc.)
- **Lists**: Which entities were found and which are missing
- **Suggestions**: Entities you should add

### 📋 Topic Completeness
Measures how comprehensively you cover expected topics:
- **Metrics**: Completeness score, topics covered, topics missing
- **Lists**: Which topics are addressed vs. missing
- **Recommendations**: Topics to add or expand

### ❓ Answer Density
Analyzes how well content answers common questions:
- **Metrics**: Answer density score, questions answered
- **Lists**: Which questions are answered vs. unanswered
- **Sections**: Quotable sections that answer questions
- **Suggestions**: Questions to address

### 📌 Citation Readiness
Identifies sections optimized for AI citation:
- **Metrics**: Citation potential, number of opportunities
- **Opportunities**: Specific sections with high quote-ability
- **Reasons**: Why each section is citation-worthy
- **Formatting**: How to improve citation potential

## Keyboard Shortcuts

When in the app:
- `Cmd/Ctrl + R` - Rerun analysis
- `Cmd/Ctrl + K` - Clear cache
- `C` - Toggle sidebar
- `S` - Save results (screenshot)

## Troubleshooting

### App won't start
```bash
# Try this instead:
python3 -m streamlit run app.py
```

### API key errors
- Make sure key starts with `sk-`
- Check for extra spaces
- Get new key at platform.openai.com/api-keys

### Slow analysis
- First run takes 1-2 minutes (normal)
- Check internet connection
- Try with shorter content first

### Import errors
```bash
pip3 install -r requirements.txt
```

## Advanced Usage

### Run on Different Port
```bash
streamlit run app.py --server.port 8502
```

### Enable Auto-reload
```bash
streamlit run app.py --server.runOnSave true
```

### Headless Mode
```bash
streamlit run app.py --server.headless true
```

## Next Steps

1. ✅ Test with sample content from each domain
2. ✅ Create custom domain config (see CONFIG_GUIDE.md)
3. ✅ Integrate into your workflow (Python API or CLI)
4. ✅ Deploy to production (see MIGRATION.md)

## Support

Issues with the Streamlit app? Check:
- [Streamlit Documentation](https://docs.streamlit.io)
- [CONFIG_GUIDE.md](docs/CONFIG_GUIDE.md)
- [MIGRATION.md](docs/MIGRATION.md)
