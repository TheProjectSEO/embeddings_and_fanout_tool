#!/usr/bin/env python3
"""
Modular Buildings Content Optimization Pipeline
- Generates OpenAI embeddings for topic entities/keywords
- Performs entity gap analysis against current content
- Creates fanout suggestions and FAQ structure
- Runs TextRazor for entity extraction with Wikipedia/Wikidata links
- Generates Article schema with nested graph-based markup
"""

import os
import json
import numpy as np
import requests
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
TEXTRAZOR_API_KEY = os.getenv("TEXTRAZOR_API_KEY")

# ============================================================
# 1. DEFINE TOPIC ENTITIES, KEYWORDS, AND REFERENCE CONTENT
# ============================================================

TARGET_KEYWORDS = [
    "modular construction",
    "what is modular construction",
    "what are modular buildings",
    "modular building design",
    "modular construction systems",
    "what is a modular building",
    "modular construction definition",
    "modular construction process",
]

# Entities that top-ranking competitors cover (from SERP analysis)
TOPIC_ENTITIES = {
    "core_concepts": [
        "modular construction",
        "modular building",
        "prefabricated construction",
        "off-site construction",
        "permanent modular construction",
        "relocatable buildings",
        "volumetric modular construction",
        "panelized modular construction",
        "flat pack modular",
        "hybrid modular construction",
        "Design for Manufacture and Assembly (DfMA)",
    ],
    "construction_process": [
        "factory-controlled manufacturing",
        "climate-controlled factory",
        "assembly-line production",
        "off-site fabrication",
        "module transportation",
        "on-site assembly",
        "permanent foundation",
        "inter-module connections",
        "crane installation",
        "parallel construction",
        "site preparation",
        "building code compliance",
    ],
    "materials_and_systems": [
        "structural steel",
        "concrete modules",
        "wood frame construction",
        "structural insulated panels",
        "HVAC systems",
        "electrical systems",
        "plumbing systems",
        "telecommunications",
        "CAD systems",
        "building information modeling BIM",
    ],
    "benefits": [
        "faster construction timeline",
        "cost savings",
        "quality control",
        "energy efficiency",
        "sustainability",
        "reduced material waste",
        "weather independence",
        "improved safety",
        "reduced carbon emissions",
        "predictability",
        "thermal performance",
    ],
    "drawbacks": [
        "transportation constraints",
        "size limitations",
        "customization limits",
        "financing challenges",
        "regulatory complexity",
        "market perception",
        "zoning laws",
    ],
    "applications": [
        "residential homes",
        "office buildings",
        "healthcare facilities",
        "educational facilities",
        "hospitality buildings",
        "disaster relief housing",
        "military housing",
        "retail buildings",
        "data centers",
        "multi-family housing",
    ],
    "industry_organizations": [
        "Modular Building Institute",
        "International Code Council",
        "HUD standards",
        "OSHA safety standards",
        "LEED certification",
        "NAHB",
    ],
    "statistics_and_data": [
        "$104.1 billion market size",
        "$140.8 billion projected by 2029",
        "6.64% of new construction starts",
        "30% to 75% faster than traditional",
        "50% time reduction",
        "90% material waste reduction",
        "60-90% work completed in factory",
    ],
}

CURRENT_CONTENT = """4 Benefits of 3D Visualization in Construction
Mobile Office Solutions
4 Benefits of 3D Visualization in Construction
Home  Blog  4 benefits of 3d visualization in construction
Have you ever wondered what your modular office will look like before it is built? How will the furniture layout look in the office? Welcome to 3D-visualization software, a way to see what things will look like ahead of time to help you to efficiently design your space.

What Is 3D Visualization?
3D visualization tools create 3-dimensional building plans. This allows the user to see images of planned structures with more clarity and detail than traditional 2D images.

3D Visualization of a building

Benefits of 3D Visualization in Construction
When it comes to 3D visualization, you get more than just a picture or animation of what your office will look like. 3D visualization offers a range of advantages to your business that includes enhanced presentation, lower costs, time savings, ease of idea sharing, ready-made marketing materials, and more.

Better Understanding of Final Product: 3D building visualization provides insight into what your design will look like before actual construction. Whether it's the building structure and layout, interior aspects such as color and texture, or exteriors like elevations and landscape, you can make real choices during the design phase. 3-dimensional visualization enables easy understanding and decision-making to avoid unnecessary design rework.
Enhanced Visual Communication: You can eliminate the need to understand architectural drawings with a 3D visualizer. Construction details and features can be easily exhibited with realistic graphics and animations.
Cost-effective: A 3D visualizer lets you quickly modify your building layout with a few clicks— rather than making time-consuming changes in the building plan. In traditional construction projects, design issues emerge during or after construction when it's too late to offer acceptable solutions. A 3D visualizer helps you identify the loopholes – knowing the issues in time lets you work on them efficiently by changing the design or offering an effective solution without wasting additional resources and cost.
Ease to Share and Market: What else can be more effective than your 3D building animation that gives the look and feel of the actual proposed structure! The animation created by a 3D visualizer can be a powerful and cost-effective marketing tool.
3D visualization can be equally beneficial when it comes to modular buildings. Mobile Modular's 360 3D visualizer lets you customize your building with an assortment of exterior wall colors, flooring options, furniture and more. It adds to the significant time savings already offered by prefabricated construction.

If you are interested in potential of 3D visualization in modular construction as a solution to your needs, contact us or request a quote today!"""


# ============================================================
# 2. GENERATE EMBEDDINGS
# ============================================================

def get_embedding(text, model="text-embedding-3-small"):
    """Generate OpenAI embedding for text."""
    response = client.embeddings.create(input=[text], model=model)
    return response.data[0].embedding


def cosine_similarity(a, b):
    """Compute cosine similarity between two vectors."""
    a, b = np.array(a), np.array(b)
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))


def generate_all_embeddings():
    """Generate embeddings for all entities, keywords, and current content."""
    print("=" * 60)
    print("PHASE 1: GENERATING EMBEDDINGS")
    print("=" * 60)

    embeddings = {
        "keywords": {},
        "entities": {},
        "current_content": None,
    }

    # Embed target keywords
    print("\n[+] Embedding target keywords...")
    for kw in TARGET_KEYWORDS:
        embeddings["keywords"][kw] = get_embedding(kw)
        print(f"    ✓ {kw}")

    # Embed topic entities (flat list)
    print("\n[+] Embedding topic entities...")
    for category, entities in TOPIC_ENTITIES.items():
        for entity in entities:
            if entity not in embeddings["entities"]:
                embeddings["entities"][entity] = get_embedding(entity)
                print(f"    ✓ [{category}] {entity}")

    # Embed current content
    print("\n[+] Embedding current content...")
    embeddings["current_content"] = get_embedding(CURRENT_CONTENT)
    print("    ✓ Current content embedded")

    return embeddings


# ============================================================
# 3. ENTITY GAP ANALYSIS
# ============================================================

def analyze_entity_gaps(embeddings):
    """Analyze which entities are missing or weak in current content."""
    print("\n" + "=" * 60)
    print("PHASE 2: ENTITY GAP ANALYSIS")
    print("=" * 60)

    content_embedding = embeddings["current_content"]

    results = {"covered": [], "weak": [], "missing": []}

    for category, entities in TOPIC_ENTITIES.items():
        print(f"\n--- {category.upper()} ---")
        for entity in entities:
            entity_emb = embeddings["entities"][entity]
            sim = cosine_similarity(content_embedding, entity_emb)

            # Check if entity text actually appears in content
            text_present = entity.lower() in CURRENT_CONTENT.lower()

            if text_present and sim > 0.3:
                status = "COVERED"
                results["covered"].append((entity, category, sim, text_present))
            elif sim > 0.25 or text_present:
                status = "WEAK"
                results["weak"].append((entity, category, sim, text_present))
            else:
                status = "MISSING"
                results["missing"].append((entity, category, sim, text_present))

            print(f"  [{status:>7}] {entity:<45} sim={sim:.4f} text={text_present}")

    # Keyword coverage
    print(f"\n--- KEYWORD COVERAGE ---")
    keyword_gaps = []
    for kw in TARGET_KEYWORDS:
        kw_emb = embeddings["keywords"][kw]
        sim = cosine_similarity(content_embedding, kw_emb)
        text_present = kw.lower() in CURRENT_CONTENT.lower()
        status = "YES" if text_present else "NO"
        print(f"  [{status:>3}] {kw:<45} sim={sim:.4f}")
        if not text_present:
            keyword_gaps.append(kw)

    # Summary
    print("\n" + "=" * 60)
    print("ENTITY GAP SUMMARY")
    print("=" * 60)
    print(f"  Covered entities:  {len(results['covered'])}")
    print(f"  Weak entities:     {len(results['weak'])}")
    print(f"  Missing entities:  {len(results['missing'])}")
    print(f"  Keyword gaps:      {len(keyword_gaps)} / {len(TARGET_KEYWORDS)}")

    print("\n  TOP MISSING ENTITIES (must add):")
    for entity, category, sim, _ in sorted(results["missing"], key=lambda x: x[2])[:20]:
        print(f"    • [{category}] {entity}")

    print("\n  WEAK ENTITIES (should strengthen):")
    for entity, category, sim, _ in results["weak"]:
        print(f"    • [{category}] {entity} (sim={sim:.4f})")

    print("\n  MISSING KEYWORDS:")
    for kw in keyword_gaps:
        print(f"    • {kw}")

    return results, keyword_gaps


# ============================================================
# 4. FANOUT GENERATION
# ============================================================

def generate_fanouts(entity_results, keyword_gaps):
    """Generate fanout content suggestions and FAQs."""
    print("\n" + "=" * 60)
    print("PHASE 3: FANOUT & FAQ GENERATION")
    print("=" * 60)

    # People Also Ask from SERP research
    paa_questions = [
        "What are the three types of modular construction?",
        "What is an example of a modular building?",
        "What is the downside of buying a modular home?",
        "Is a modular building real property?",
        "What is meant by modular construction?",
        "How much does a 2000 sq ft modular home cost?",
        "What are the disadvantages of modular construction?",
        "What is the lifespan of a modular home?",
        "Is it cheaper to build a house or get a modular?",
        "Which is better, prefab or modular homes?",
        "What type of walls do modular homes have?",
        "Can a modular home be moved again?",
    ]

    # Generate comprehensive FAQs that incorporate missing entities
    faqs = [
        {
            "question": "What is modular construction?",
            "target_keywords": ["modular construction definition", "what is modular construction"],
            "target_entities": ["modular construction", "off-site construction", "factory-controlled manufacturing"],
            "answer_brief": "Modular construction is a building method where structures are manufactured off-site in a climate-controlled factory environment, then transported and assembled at the final location. Unlike traditional site-built construction, 60-90% of the work is completed in the factory."
        },
        {
            "question": "What are modular buildings?",
            "target_keywords": ["what are modular buildings", "what is a modular building"],
            "target_entities": ["modular building", "prefabricated construction", "permanent modular construction"],
            "answer_brief": "Modular buildings are prefabricated structures built in sections (modules) at a manufacturing facility, then transported to a construction site for assembly on a permanent or temporary foundation. They meet the same building codes as conventional buildings."
        },
        {
            "question": "What are the types of modular construction?",
            "target_keywords": ["modular construction systems"],
            "target_entities": ["permanent modular construction", "relocatable buildings", "volumetric modular construction", "panelized modular construction", "hybrid modular construction"],
            "answer_brief": "The main types are: (1) Permanent Modular Construction (PMC), (2) Relocatable Buildings, (3) Volumetric Modular, (4) Panelized Modular, (5) Flat Pack Modular, and (6) Hybrid Modular combining multiple approaches."
        },
        {
            "question": "What is the modular construction process?",
            "target_keywords": ["modular construction process"],
            "target_entities": ["Design for Manufacture and Assembly (DfMA)", "factory-controlled manufacturing", "module transportation", "on-site assembly", "parallel construction"],
            "answer_brief": "The process includes: design using DfMA and BIM, simultaneous site preparation and factory fabrication, module transportation via flatbed trucks, crane placement on foundations, and final on-site assembly with inter-module connections."
        },
        {
            "question": "How does modular building design work?",
            "target_keywords": ["modular building design"],
            "target_entities": ["CAD systems", "building information modeling BIM", "Design for Manufacture and Assembly (DfMA)"],
            "answer_brief": "Modular building design uses CAD and BIM software following DfMA principles to optimize factory manufacturing. Designs account for transportation size limits, structural integrity during transit, and on-site assembly requirements."
        },
        {
            "question": "What are the advantages of modular construction?",
            "target_keywords": ["modular construction"],
            "target_entities": ["faster construction timeline", "cost savings", "quality control", "sustainability", "reduced material waste", "energy efficiency"],
            "answer_brief": "Key advantages include 30-75% faster completion, significant cost savings, superior quality control, up to 90% reduction in material waste, improved energy efficiency, and enhanced sustainability with lower carbon emissions."
        },
        {
            "question": "What are the disadvantages of modular construction?",
            "target_keywords": ["modular construction"],
            "target_entities": ["transportation constraints", "size limitations", "customization limits", "financing challenges", "regulatory complexity"],
            "answer_brief": "Disadvantages include transportation logistics for large modules, size limitations per module, customization constraints due to standardization, financing challenges, and varying zoning laws and building codes across jurisdictions."
        },
        {
            "question": "What is the difference between modular and prefab buildings?",
            "target_keywords": ["modular construction definition"],
            "target_entities": ["modular construction", "prefabricated construction"],
            "answer_brief": "Modular buildings are complete volumetric structures assembled from factory-built sections. Prefab (prefabrication) is broader—it includes any component manufactured off-site, such as wall panels, trusses, or bathroom pods, which are then integrated into traditional builds."
        },
        {
            "question": "What industries use modular construction?",
            "target_keywords": ["modular construction"],
            "target_entities": ["healthcare facilities", "educational facilities", "residential homes", "office buildings", "hospitality buildings", "data centers", "disaster relief housing"],
            "answer_brief": "Modular construction serves healthcare (hospitals, clinics), education (classrooms, labs), residential (single and multi-family), commercial (offices, retail), hospitality (hotels), military housing, disaster relief, and increasingly data centers."
        },
        {
            "question": "How long do modular buildings last?",
            "target_keywords": ["what are modular buildings"],
            "target_entities": ["permanent modular construction"],
            "answer_brief": "Permanent modular buildings are engineered for multi-decade lifespans, equivalent to traditionally constructed buildings. Many WWII-era prefabricated structures remain operational today. Longevity depends on materials, maintenance, and whether the structure was designed as permanent or temporary."
        },
        {
            "question": "Is modular construction cheaper than traditional building?",
            "target_keywords": ["modular construction"],
            "target_entities": ["cost savings", "reduced material waste", "faster construction timeline"],
            "answer_brief": "Modular construction typically delivers cost savings through reduced labor costs, minimized material waste (up to 90% less), compressed timelines, and fewer weather delays. The modular market is valued at $104.1 billion and projected to reach $140.8 billion by 2029."
        },
        {
            "question": "What materials are used in modular construction?",
            "target_keywords": ["modular construction systems"],
            "target_entities": ["structural steel", "concrete modules", "wood frame construction", "structural insulated panels"],
            "answer_brief": "Common materials include structural steel frames, concrete, wood framing, and structural insulated panels (SIPs). Modules come pre-fitted with HVAC, electrical, plumbing, and telecommunications systems."
        },
    ]

    # Fanout topics for internal linking / supporting content
    fanouts = [
        {
            "topic": "Modular Construction vs. Traditional Construction: A Complete Comparison",
            "target_keywords": ["modular construction", "modular construction definition"],
            "entities_to_cover": ["cost savings", "faster construction timeline", "quality control", "parallel construction"],
        },
        {
            "topic": "Types of Modular Construction Systems Explained",
            "target_keywords": ["modular construction systems"],
            "entities_to_cover": ["volumetric modular construction", "panelized modular construction", "hybrid modular construction", "flat pack modular"],
        },
        {
            "topic": "The Modular Construction Process: From Design to Assembly",
            "target_keywords": ["modular construction process"],
            "entities_to_cover": ["Design for Manufacture and Assembly (DfMA)", "factory-controlled manufacturing", "module transportation", "on-site assembly"],
        },
        {
            "topic": "Modular Building Design: How BIM and DfMA Drive Modern Construction",
            "target_keywords": ["modular building design"],
            "entities_to_cover": ["building information modeling BIM", "CAD systems", "Design for Manufacture and Assembly (DfMA)"],
        },
        {
            "topic": "Sustainability in Modular Construction: Environmental Benefits",
            "target_keywords": ["modular construction"],
            "entities_to_cover": ["sustainability", "reduced carbon emissions", "reduced material waste", "energy efficiency", "LEED certification"],
        },
    ]

    print("\n[PAA QUESTIONS FROM SERP]")
    for q in paa_questions:
        print(f"  • {q}")

    print(f"\n[GENERATED FAQs: {len(faqs)}]")
    for faq in faqs:
        print(f"\n  Q: {faq['question']}")
        print(f"     Keywords: {', '.join(faq['target_keywords'])}")
        print(f"     Entities: {', '.join(faq['target_entities'])}")

    print(f"\n[FANOUT TOPICS: {len(fanouts)}]")
    for f in fanouts:
        print(f"\n  → {f['topic']}")
        print(f"    Keywords: {', '.join(f['target_keywords'])}")
        print(f"    Entities: {', '.join(f['entities_to_cover'])}")

    return faqs, fanouts, paa_questions


# ============================================================
# 5. TEXTRAZOR ENTITY EXTRACTION
# ============================================================

def run_textrazor(content):
    """Run TextRazor API to extract entities with Wikipedia/Wikidata links."""
    print("\n" + "=" * 60)
    print("PHASE 4: TEXTRAZOR ENTITY EXTRACTION")
    print("=" * 60)

    url = "https://api.textrazor.com/"
    headers = {
        "X-TextRazor-Key": TEXTRAZOR_API_KEY,
        "Content-Type": "application/x-www-form-urlencoded",
    }
    data = {
        "text": content,
        "extractors": "entities,topics",
    }

    response = requests.post(url, headers=headers, data=data)

    if response.status_code != 200:
        print(f"  [ERROR] TextRazor API returned {response.status_code}: {response.text}")
        return None

    result = response.json()
    entities = result.get("response", {}).get("entities", [])
    topics = result.get("response", {}).get("topics", [])

    # Deduplicate and sort entities by relevance
    seen = set()
    unique_entities = []
    for e in sorted(entities, key=lambda x: x.get("relevanceScore", 0), reverse=True):
        eid = e.get("entityId", e.get("matchedText", ""))
        if eid not in seen:
            seen.add(eid)
            unique_entities.append(e)

    print(f"\n  Extracted {len(unique_entities)} unique entities")
    print(f"  Extracted {len(topics)} topics")

    print("\n  TOP ENTITIES:")
    for e in unique_entities[:30]:
        wiki_link = e.get("wikiLink", "N/A")
        wikidata_id = e.get("wikidataId", "N/A")
        relevance = e.get("relevanceScore", 0)
        confidence = e.get("confidenceScore", 0)
        entity_id = e.get("entityId", e.get("matchedText", "unknown"))
        freebase_types = e.get("freebaseTypes", [])

        print(f"    • {entity_id}")
        print(f"      Relevance: {relevance:.3f} | Confidence: {confidence:.3f}")
        print(f"      Wikipedia: {wiki_link}")
        print(f"      Wikidata: https://www.wikidata.org/wiki/{wikidata_id}" if wikidata_id != "N/A" else "      Wikidata: N/A")
        if freebase_types:
            print(f"      Types: {', '.join(freebase_types[:5])}")

    return unique_entities, topics


# ============================================================
# 6. SCHEMA GENERATION
# ============================================================

def generate_schema(textrazor_entities, faqs):
    """Generate Article schema with nested graph-based markup using TextRazor entities."""
    print("\n" + "=" * 60)
    print("PHASE 5: SCHEMA GENERATION")
    print("=" * 60)

    # Build entity mentions for schema
    mentioned_entities = []
    if textrazor_entities:
        for e in textrazor_entities[:20]:
            entity_data = {
                "@type": "Thing",
                "name": e.get("entityId", e.get("matchedText", "")),
            }
            if e.get("wikiLink"):
                entity_data["sameAs"] = [e["wikiLink"]]
                if e.get("wikidataId"):
                    entity_data["sameAs"].append(f"https://www.wikidata.org/wiki/{e['wikidataId']}")
            if e.get("wikidataId"):
                entity_data["@id"] = f"https://www.wikidata.org/wiki/{e['wikidataId']}"

            mentioned_entities.append(entity_data)

    # Build FAQ schema items
    faq_items = []
    for faq in faqs:
        faq_items.append({
            "@type": "Question",
            "name": faq["question"],
            "acceptedAnswer": {
                "@type": "Answer",
                "text": faq["answer_brief"],
            }
        })

    # Build the nested graph-based schema
    schema = {
        "@context": "https://schema.org",
        "@graph": [
            # 1. WebPage
            {
                "@type": "WebPage",
                "@id": "https://www.mobilemodular.com/blog/guide-to-modular-buildings#webpage",
                "url": "https://www.mobilemodular.com/blog/guide-to-modular-buildings",
                "name": "Complete Guide to Modular Buildings: Definition, Types, Process & Benefits",
                "description": "Learn what modular buildings are, how modular construction works, types of modular construction systems, the building process, benefits, and applications across industries.",
                "isPartOf": {"@id": "https://www.mobilemodular.com/#website"},
                "primaryImageOfPage": {"@id": "https://www.mobilemodular.com/blog/guide-to-modular-buildings#primaryimage"},
                "breadcrumb": {"@id": "https://www.mobilemodular.com/blog/guide-to-modular-buildings#breadcrumb"},
                "inLanguage": "en-US",
            },
            # 2. WebSite
            {
                "@type": "WebSite",
                "@id": "https://www.mobilemodular.com/#website",
                "url": "https://www.mobilemodular.com/",
                "name": "Mobile Modular",
                "publisher": {"@id": "https://www.mobilemodular.com/#organization"},
                "inLanguage": "en-US",
            },
            # 3. Organization
            {
                "@type": "Organization",
                "@id": "https://www.mobilemodular.com/#organization",
                "name": "Mobile Modular",
                "url": "https://www.mobilemodular.com/",
                "parentOrganization": {
                    "@type": "Corporation",
                    "name": "McGrath RentCorp",
                    "url": "https://www.mgrc.com/",
                    "sameAs": "https://en.wikipedia.org/wiki/McGrath_RentCorp",
                },
                "sameAs": [
                    "https://www.linkedin.com/company/mobile-modular/",
                ],
            },
            # 4. BreadcrumbList
            {
                "@type": "BreadcrumbList",
                "@id": "https://www.mobilemodular.com/blog/guide-to-modular-buildings#breadcrumb",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": 1,
                        "name": "Home",
                        "item": "https://www.mobilemodular.com/",
                    },
                    {
                        "@type": "ListItem",
                        "position": 2,
                        "name": "Blog",
                        "item": "https://www.mobilemodular.com/blog",
                    },
                    {
                        "@type": "ListItem",
                        "position": 3,
                        "name": "Guide to Modular Buildings",
                    },
                ],
            },
            # 5. Article (main)
            {
                "@type": "Article",
                "@id": "https://www.mobilemodular.com/blog/guide-to-modular-buildings#article",
                "headline": "Complete Guide to Modular Buildings: Definition, Types, Process & Benefits",
                "description": "Comprehensive guide covering what modular buildings are, the modular construction process, types of modular construction systems, design principles, benefits, drawbacks, and industry applications.",
                "isPartOf": {"@id": "https://www.mobilemodular.com/blog/guide-to-modular-buildings#webpage"},
                "mainEntityOfPage": {"@id": "https://www.mobilemodular.com/blog/guide-to-modular-buildings#webpage"},
                "image": {"@id": "https://www.mobilemodular.com/blog/guide-to-modular-buildings#primaryimage"},
                "author": {"@id": "https://www.mobilemodular.com/#organization"},
                "publisher": {"@id": "https://www.mobilemodular.com/#organization"},
                "datePublished": "2025-01-15",
                "dateModified": "2026-02-16",
                "inLanguage": "en-US",
                "keywords": ", ".join(TARGET_KEYWORDS),
                "about": mentioned_entities[:10] if mentioned_entities else [
                    {
                        "@type": "Thing",
                        "name": "Modular building",
                        "sameAs": [
                            "https://en.wikipedia.org/wiki/Modular_building",
                            "https://www.wikidata.org/wiki/Q1781867",
                        ],
                    },
                    {
                        "@type": "Thing",
                        "name": "Prefabrication",
                        "sameAs": [
                            "https://en.wikipedia.org/wiki/Prefabrication",
                            "https://www.wikidata.org/wiki/Q1391573",
                        ],
                    },
                    {
                        "@type": "Thing",
                        "name": "Construction",
                        "sameAs": [
                            "https://en.wikipedia.org/wiki/Construction",
                            "https://www.wikidata.org/wiki/Q385378",
                        ],
                    },
                ],
                "mentions": mentioned_entities if mentioned_entities else [],
            },
            # 6. ImageObject
            {
                "@type": "ImageObject",
                "@id": "https://www.mobilemodular.com/blog/guide-to-modular-buildings#primaryimage",
                "url": "https://www.mobilemodular.com/images/blog/modular-buildings-guide.jpg",
                "width": 1200,
                "height": 630,
                "caption": "Modular building construction process showing factory-built modules being assembled on-site",
            },
            # 7. FAQPage
            {
                "@type": "FAQPage",
                "@id": "https://www.mobilemodular.com/blog/guide-to-modular-buildings#faq",
                "mainEntity": faq_items,
                "isPartOf": {"@id": "https://www.mobilemodular.com/blog/guide-to-modular-buildings#webpage"},
            },
            # 8. DefinedTerm for core concept
            {
                "@type": "DefinedTerm",
                "@id": "https://www.mobilemodular.com/blog/guide-to-modular-buildings#modular-construction",
                "name": "Modular Construction",
                "description": "A construction method where buildings are manufactured off-site in factory-controlled conditions, transported as modules, and assembled at the final location.",
                "sameAs": [
                    "https://en.wikipedia.org/wiki/Modular_building",
                    "https://www.wikidata.org/wiki/Q1781867",
                ],
                "inDefinedTermSet": {
                    "@type": "DefinedTermSet",
                    "name": "Construction Methods",
                },
            },
        ],
    }

    # Pretty print
    schema_json = json.dumps(schema, indent=2)
    print(f"\n  Schema generated with {len(schema['@graph'])} graph nodes")
    print(f"  Entity mentions: {len(mentioned_entities)}")
    print(f"  FAQ items: {len(faq_items)}")

    return schema, schema_json


# ============================================================
# 7. OPTIMIZED CONTENT STRUCTURE
# ============================================================

def generate_optimized_content(entity_results, faqs, fanouts):
    """Generate the optimized content structure with entity/keyword annotations."""
    print("\n" + "=" * 60)
    print("PHASE 6: OPTIMIZED CONTENT STRUCTURE")
    print("=" * 60)

    content_structure = """
================================================================================
OPTIMIZED CONTENT: Complete Guide to Modular Buildings
URL: /blog/guide-to-modular-buildings
================================================================================

TARGET KEYWORDS: modular construction, what is modular construction,
what are modular buildings, modular building design, modular construction systems,
what is a modular building, modular construction definition, modular construction process

================================================================================

## H1: Complete Guide to Modular Buildings: Definition, Types, Process & Benefits
[KEYWORDS: what are modular buildings, modular construction]
[ENTITIES: modular building, modular construction]

Brief intro paragraph establishing topical authority. Define modular buildings
immediately for featured snippet capture.

---

## H2: What Is Modular Construction? [Definition]
[KEYWORDS: what is modular construction, modular construction definition, what is a modular building]
[ENTITIES: modular construction, off-site construction, factory-controlled manufacturing, prefabricated construction]

Modular construction is a building method where structures are manufactured
off-site in a climate-controlled factory environment using assembly-line production
methods. Each section—called a module—is built to completion (including electrical,
plumbing, HVAC, and interior finishes), then transported to the construction site
and assembled on a permanent foundation.

Unlike traditional site-built construction, 60-90% of the work is completed in the
factory. The Modular Building Institute (MBI) reports that modular construction
represents 6.64% of new construction starts.

KEY STAT: The global modular construction market is valued at $104.1 billion and
projected to reach $140.8 billion by 2029.

### H3: Modular Construction vs. Prefabricated Construction
[ENTITIES: prefabricated construction, modular building]

Modular buildings are complete volumetric structures. Prefabrication refers to
individual components (wall panels, trusses, bathroom pods) manufactured off-site
for integration into traditional builds.

### H3: Modular Buildings vs. Manufactured Homes
[ENTITIES: HUD standards, building code compliance]

Modular buildings comply with local/state building codes (same as conventional).
Manufactured homes follow federal HUD standards and are built on a permanent
steel chassis.

---

## H2: Types of Modular Construction Systems
[KEYWORDS: modular construction systems]
[ENTITIES: permanent modular construction, relocatable buildings, volumetric modular construction, panelized modular construction, flat pack modular, hybrid modular construction]

### H3: Permanent Modular Construction (PMC)
Factory-built modules placed on permanent foundations for indefinite occupancy.
Meet all residential and commercial building codes.

### H3: Relocatable Buildings
Temporary modular structures designed for reuse and relocation. Common for
construction site offices, classroom overflow, and disaster relief.

### H3: Volumetric Modular Construction
Three-dimensional modules completed with all interior finishes (fixtures,
bathrooms, kitchens) before delivery. Maximizes off-site work.

### H3: Panelized Modular Construction
Flat wall panels, floor cassettes, and roof sections manufactured off-site
and assembled on-site. Allows more design flexibility than volumetric.

### H3: Flat Pack Modular
Components shipped flat and assembled at the site. Lower transportation costs
but requires more on-site labor.

### H3: Hybrid Modular Construction
Combines volumetric modules with panelized or traditional elements for maximum
design flexibility while retaining modular efficiency.

---

## H2: The Modular Construction Process: From Design to Assembly
[KEYWORDS: modular construction process]
[ENTITIES: Design for Manufacture and Assembly (DfMA), CAD systems, building information modeling BIM, factory-controlled manufacturing, module transportation, on-site assembly, parallel construction, inter-module connections, crane installation]

### H3: Step 1 — Design & Engineering
Architects use CAD and Building Information Modeling (BIM) software following
Design for Manufacture and Assembly (DfMA) principles. Designs optimize for
factory efficiency, transportation constraints, and on-site assembly.

### H3: Step 2 — Site Preparation (Parallel)
Foundation work, utility connections, and site grading begin simultaneously
with factory manufacturing—a key advantage called parallel construction.

### H3: Step 3 — Factory Manufacturing
Modules are fabricated in a climate-controlled factory. Workers install
structural steel or wood framing, electrical wiring, plumbing, HVAC systems,
insulation, drywall, flooring, and fixtures. Quality control inspections occur
at each stage.

### H3: Step 4 — Transportation
Completed modules are transported via flatbed trucks to the construction site.
Module dimensions must comply with road transport regulations.

### H3: Step 5 — On-Site Assembly
Cranes lift and place modules onto prepared foundations. Inter-module connections
(structural, electrical, plumbing) are completed. Final inspections verify
building code compliance.

---

## H2: Modular Building Design Principles
[KEYWORDS: modular building design]
[ENTITIES: building information modeling BIM, CAD systems, Design for Manufacture and Assembly (DfMA), structural steel, concrete modules, wood frame construction, structural insulated panels]

### H3: Materials Used in Modular Construction
- Structural steel frames
- Concrete
- Wood framing (light-gauge and heavy timber)
- Structural Insulated Panels (SIPs)

### H3: Design Technology
Modern modular design relies on BIM and CAD systems to coordinate factory
production, manage assembly tolerances, and ensure structural integrity during
transportation and crane installation.

### H3: 3D Visualization in Modular Design
3D visualization tools create detailed building plans, allowing clients to
see modular offices and buildings before construction. Mobile Modular's 360
3D visualizer lets you customize exterior wall colors, flooring, and furniture.

---

## H2: Benefits of Modular Construction
[KEYWORDS: modular construction]
[ENTITIES: faster construction timeline, cost savings, quality control, energy efficiency, sustainability, reduced material waste, weather independence, improved safety, reduced carbon emissions, predictability, thermal performance]

### H3: Faster Construction (30-75% Time Savings)
Parallel construction means site preparation and factory manufacturing happen
simultaneously, delivering projects 30-75% faster than traditional methods.

### H3: Cost Savings
Consolidated factory locations reduce labor, material waste (up to 90% less),
and weather-related delays, delivering significant cost savings.

### H3: Superior Quality Control
Factory-controlled environments enable standardized inspections, consistent
materials, and repeatable processes. Each module undergoes quality checks.

### H3: Energy Efficiency & Sustainability
Airtight construction with quality insulation delivers superior thermal
performance. Reduced transportation, minimized waste, and lower carbon
emissions make modular construction a sustainable building choice. Projects
can qualify for LEED certification.

### H3: Improved Safety
Factory environments are safer than open construction sites. OSHA safety
standards apply, and controlled conditions reduce weather exposure risks.

---

## H2: Challenges and Limitations of Modular Construction
[ENTITIES: transportation constraints, size limitations, customization limits, financing challenges, regulatory complexity, zoning laws, market perception]

### H3: Transportation and Size Constraints
Module dimensions are limited by road transport regulations. Large modules
require crane equipment for placement.

### H3: Customization Limitations
Standardization, while efficient, can limit personalization compared to
traditional site-built construction.

### H3: Financing and Regulatory Challenges
Some lenders are unfamiliar with modular construction financing. Zoning laws
and building codes vary by jurisdiction, requiring regulatory navigation.

### H3: Market Perception
Many people still confuse modular construction with mobile or manufactured
homes, though quality and durability are equivalent to conventional buildings.

---

## H2: Modular Construction Applications by Industry
[ENTITIES: residential homes, office buildings, healthcare facilities, educational facilities, hospitality buildings, disaster relief housing, military housing, retail buildings, data centers, multi-family housing]

### H3: Healthcare & Medical Facilities
Hospitals and clinics use modular construction for rapid expansion. Factory-controlled
environments ensure clean, precise manufacturing of medical spaces.

### H3: Education
Modular classrooms, laboratories, libraries, and gymnasiums serve both temporary
overflow and permanent campus expansion.

### H3: Commercial & Office Space
Customizable modular offices for growing organizations. Available as new
construction or refurbished units.

### H3: Residential & Multi-Family Housing
Single-family homes, apartments, and multi-family developments. Growing
solution for affordable housing shortages.

### H3: Hospitality
Hotels and hospitality venues leverage modular construction for faster
time-to-revenue with consistent room quality.

### H3: Emergency & Disaster Relief
Relocatable modular buildings provide rapid deployment for emergency
housing, medical facilities, and temporary infrastructure.

---

## H2: Frequently Asked Questions About Modular Buildings
[Schema: FAQPage — see generated schema]

{FAQ SECTION — 12 questions with full answers as detailed in Phase 3}

---

## H2: The Future of Modular Construction
[ENTITIES: Modular Building Institute, sustainability, building information modeling BIM]

The modular construction industry continues to grow, driven by demand for faster,
more sustainable building methods. Advances in BIM technology, robotics, and
sustainable materials are expanding what's possible with modular construction.

---

## CTA Section
Contact Mobile Modular for your modular building needs. Request a quote or
use our 3D visualizer to customize your space.

================================================================================
INTERNAL LINKING / FANOUT OPPORTUNITIES:
================================================================================
1. → /blog/modular-vs-traditional-construction
2. → /blog/types-of-modular-construction-systems
3. → /blog/modular-construction-process-explained
4. → /blog/modular-building-design-bim-dfma
5. → /blog/sustainability-modular-construction
================================================================================
"""
    print(content_structure)
    return content_structure


# ============================================================
# MAIN EXECUTION
# ============================================================

def main():
    print("╔══════════════════════════════════════════════════════════╗")
    print("║  MODULAR BUILDINGS — CONTENT OPTIMIZATION PIPELINE     ║")
    print("╚══════════════════════════════════════════════════════════╝\n")

    # Phase 1: Generate embeddings
    embeddings = generate_all_embeddings()

    # Phase 2: Entity gap analysis
    entity_results, keyword_gaps = analyze_entity_gaps(embeddings)

    # Phase 3: Fanout & FAQ generation
    faqs, fanouts, paa_questions = generate_fanouts(entity_results, keyword_gaps)

    # Phase 4: TextRazor entity extraction on OPTIMIZED content
    # We run TextRazor on a comprehensive version of the optimized content
    optimized_text = """
    Modular buildings are prefabricated structures manufactured off-site in a climate-controlled factory environment,
    then transported and assembled at the final construction site. Modular construction is a building method where
    60-90% of work is completed in factory-controlled conditions using assembly-line production methods.

    The modular construction process follows Design for Manufacture and Assembly (DfMA) principles, utilizing CAD
    systems and Building Information Modeling (BIM) for precise design. Site preparation and factory manufacturing
    occur simultaneously through parallel construction, significantly reducing project timelines by 30-75%.

    Types of modular construction systems include Permanent Modular Construction (PMC), relocatable buildings,
    volumetric modular construction, panelized modular construction, flat pack modular, and hybrid modular
    construction. Materials range from structural steel and concrete to wood framing and structural insulated panels.

    The Modular Building Institute reports modular construction represents 6.64% of new construction starts, with the
    global market valued at $104.1 billion projected to reach $140.8 billion by 2029. Benefits include faster
    construction timelines, cost savings, superior quality control, energy efficiency, sustainability with up to 90%
    reduction in material waste, and reduced carbon emissions.

    Applications span healthcare facilities, educational facilities, residential homes, office buildings, hospitality
    buildings, disaster relief housing, military housing, retail buildings, data centers, and multi-family housing.
    Modular buildings meet the same building codes as conventional construction, with permanent modular buildings
    engineered for multi-decade lifespans.

    Challenges include transportation constraints, size limitations, customization limits, financing challenges,
    regulatory complexity with varying zoning laws, and market perception issues. The International Code Council
    and OSHA safety standards govern modular construction quality and safety. Projects can qualify for LEED
    certification, demonstrating commitment to sustainable building practices.

    Mobile Modular, a division of McGrath RentCorp, offers modular building solutions including offices, classrooms,
    healthcare facilities, and restrooms with 3D visualization tools for design customization.
    """

    textrazor_result = run_textrazor(optimized_text)
    textrazor_entities = textrazor_result[0] if textrazor_result else None
    textrazor_topics = textrazor_result[1] if textrazor_result else None

    # Phase 5: Generate schema
    schema, schema_json = generate_schema(textrazor_entities, faqs)

    # Phase 6: Generate optimized content structure
    content_structure = generate_optimized_content(entity_results, faqs, fanouts)

    # Save all outputs
    output_dir = "/Users/adityaaman/Desktop/embeddings_and_fanout_tool/output"
    os.makedirs(output_dir, exist_ok=True)

    # Save embeddings
    embeddings_export = {
        "keywords": {k: v[:10] for k, v in embeddings["keywords"].items()},  # Save first 10 dims as sample
        "entity_count": len(embeddings["entities"]),
        "model": "text-embedding-3-small",
    }
    with open(f"{output_dir}/embeddings_summary.json", "w") as f:
        json.dump(embeddings_export, f, indent=2)

    # Save entity gap analysis
    gap_analysis = {
        "covered": [(e, c, float(s)) for e, c, s, _ in entity_results["covered"]],
        "weak": [(e, c, float(s)) for e, c, s, _ in entity_results["weak"]],
        "missing": [(e, c, float(s)) for e, c, s, _ in entity_results["missing"]],
        "keyword_gaps": keyword_gaps,
    }
    with open(f"{output_dir}/entity_gap_analysis.json", "w") as f:
        json.dump(gap_analysis, f, indent=2)

    # Save FAQs
    with open(f"{output_dir}/faqs.json", "w") as f:
        json.dump(faqs, f, indent=2)

    # Save fanouts
    with open(f"{output_dir}/fanouts.json", "w") as f:
        json.dump(fanouts, f, indent=2)

    # Save schema
    with open(f"{output_dir}/article_schema.json", "w") as f:
        f.write(schema_json)

    # Save TextRazor entities
    if textrazor_entities:
        tr_export = []
        for e in textrazor_entities[:30]:
            tr_export.append({
                "entityId": e.get("entityId", ""),
                "matchedText": e.get("matchedText", ""),
                "relevanceScore": e.get("relevanceScore", 0),
                "confidenceScore": e.get("confidenceScore", 0),
                "wikiLink": e.get("wikiLink", ""),
                "wikidataId": e.get("wikidataId", ""),
                "freebaseTypes": e.get("freebaseTypes", []),
            })
        with open(f"{output_dir}/textrazor_entities.json", "w") as f:
            json.dump(tr_export, f, indent=2)

    # Save content structure
    with open(f"{output_dir}/optimized_content_structure.txt", "w") as f:
        f.write(content_structure)

    print("\n" + "=" * 60)
    print("ALL OUTPUTS SAVED TO: output/")
    print("=" * 60)
    print("  • embeddings_summary.json")
    print("  • entity_gap_analysis.json")
    print("  • faqs.json")
    print("  • fanouts.json")
    print("  • article_schema.json")
    print("  • textrazor_entities.json")
    print("  • optimized_content_structure.txt")
    print("=" * 60)


if __name__ == "__main__":
    main()
