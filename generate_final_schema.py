#!/usr/bin/env python3
"""
Generate final Article schema with TextRazor entity extraction.
Reads the final article, runs TextRazor, and produces @graph schema JSON.
"""

import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

TEXTRAZOR_API_KEY = os.getenv("TEXTRAZOR_API_KEY")

# Read the final article
with open("output/final_article.md", "r") as f:
    article_text = f.read()

# Strip frontmatter for TextRazor
content_start = article_text.find("# What Are Modular Buildings")
clean_text = article_text[content_start:] if content_start != -1 else article_text

# Truncate to ~6000 chars for TextRazor (API limit considerations)
# Take the most entity-rich sections (definition, types, process, benefits)
sections_to_analyze = clean_text[:6000]

print("Running TextRazor on final article content...")
print(f"  Content length: {len(sections_to_analyze)} characters")

# Call TextRazor
url = "https://api.textrazor.com/"
headers = {
    "X-TextRazor-Key": TEXTRAZOR_API_KEY,
    "Content-Type": "application/x-www-form-urlencoded",
}
data = {
    "text": sections_to_analyze,
    "extractors": "entities,topics",
}

response = requests.post(url, headers=headers, data=data)

if response.status_code != 200:
    print(f"ERROR: TextRazor returned {response.status_code}")
    print(response.text)
    exit(1)

result = response.json()
entities = result.get("response", {}).get("entities", [])
topics = result.get("response", {}).get("topics", [])

# Deduplicate entities
seen = set()
unique_entities = []
for e in sorted(entities, key=lambda x: x.get("relevanceScore", 0), reverse=True):
    eid = e.get("entityId", e.get("matchedText", ""))
    if eid not in seen and e.get("wikiLink"):
        seen.add(eid)
        unique_entities.append(e)

print(f"  Extracted {len(unique_entities)} unique entities with Wikipedia links")
print(f"  Extracted {len(topics)} topics")

# Print top entities
print("\n  TOP 25 ENTITIES:")
for e in unique_entities[:25]:
    print(f"    {e.get('entityId', '?'):<45} rel={e.get('relevanceScore', 0):.3f}  wiki={e.get('wikidataId', 'N/A')}")

# Build schema entity references
def make_entity_ref(e):
    ref = {
        "@type": "Thing",
        "name": e.get("entityId", e.get("matchedText", "")),
    }
    same_as = []
    if e.get("wikiLink"):
        same_as.append(e["wikiLink"])
    if e.get("wikidataId"):
        same_as.append(f"https://www.wikidata.org/wiki/{e['wikidataId']}")
        ref["@id"] = f"https://www.wikidata.org/wiki/{e['wikidataId']}"
    if same_as:
        ref["sameAs"] = same_as
    return ref


# Top 10 for "about", top 20 for "mentions"
about_entities = [make_entity_ref(e) for e in unique_entities[:10]]
mention_entities = [make_entity_ref(e) for e in unique_entities[:20]]

# FAQ items
faqs = [
    ("What is modular construction?",
     "Modular construction is a building method where structures are manufactured off-site in a climate-controlled factory, then transported and assembled at the final location. Between 60% and 90% of the work is completed in the factory, and the finished building meets the same codes as conventional construction."),
    ("What are modular buildings?",
     "Modular buildings are prefabricated structures built in sections—called modules—at a manufacturing facility. Modules are transported to the construction site and assembled on a permanent or temporary foundation. They meet the same building codes as traditionally constructed buildings and serve applications from offices and classrooms to hospitals and data centers."),
    ("What are the types of modular construction?",
     "The main types are: Permanent Modular Construction (PMC) for indefinite-use buildings, relocatable buildings for flexible reuse, volumetric modular construction with fully finished 3D modules, panelized construction using flat panels assembled on-site, flat pack modular for lower transportation costs, and hybrid modular combining multiple approaches."),
    ("What is the modular construction process?",
     "The process includes five phases: design using BIM and DfMA principles, parallel site preparation and factory manufacturing, module transportation via flatbed trucks, crane-assisted on-site assembly with inter-module connections, and final inspections for building code compliance."),
    ("How does modular building design work?",
     "Modular building design uses BIM and CAD software following DfMA principles to optimize structures for factory production. Designs account for transportation size limits, structural integrity during crane lifting and transit, and efficient on-site assembly."),
    ("What are the advantages of modular construction?",
     "Key advantages include 30% to 75% faster project completion, significant cost savings through reduced labor and material waste (up to 90% less waste), superior quality control in factory environments, improved energy efficiency and sustainability, enhanced safety, and the predictability of factory-based production."),
    ("What are the disadvantages of modular construction?",
     "Challenges include transportation logistics for oversized modules, some design limitations due to standardization, financing complexity with lenders unfamiliar with modular construction, varying zoning laws and building codes across jurisdictions, and lingering market perception issues."),
    ("What is the difference between modular and prefab buildings?",
     "Modular construction produces complete three-dimensional building sections assembled on-site. Prefabrication is a broader term encompassing any component manufactured off-site—including wall panels, trusses, and bathroom pods—that may be integrated into traditional construction. All modular buildings are prefabricated, but not all prefabrication is modular."),
    ("What industries use modular construction?",
     "Modular construction serves healthcare (hospitals, clinics), education (classrooms, labs), residential (single-family and multi-family), commercial (offices, retail), hospitality (hotels), military housing, disaster relief, industrial facilities, and increasingly data centers."),
    ("How long do modular buildings last?",
     "Permanent modular buildings are engineered for multi-decade lifespans equivalent to traditionally constructed buildings. Many World War II-era prefabricated structures remain operational today. Longevity depends on materials, maintenance, and design intent."),
    ("Is modular construction more cost-effective than traditional building?",
     "Modular construction typically delivers cost savings through reduced labor costs, minimized material waste, compressed timelines, fewer weather delays, and more predictable budgeting. The degree of savings depends on project size, location, and complexity."),
    ("What materials are used in modular construction?",
     "Common materials include structural steel frames, concrete, wood framing, and Structural Insulated Panels (SIPs). Modules are pre-fitted with HVAC, electrical, plumbing, and telecommunications systems during factory production."),
]

faq_schema_items = [
    {
        "@type": "Question",
        "name": q,
        "acceptedAnswer": {
            "@type": "Answer",
            "text": a,
        }
    }
    for q, a in faqs
]

# Build the complete @graph schema
schema = {
    "@context": "https://schema.org",
    "@graph": [
        # 1. WebPage
        {
            "@type": "WebPage",
            "@id": "https://www.mobilemodular.com/blog/guide-to-modular-buildings#webpage",
            "url": "https://www.mobilemodular.com/blog/guide-to-modular-buildings",
            "name": "What Are Modular Buildings? The Complete Guide to Modular Construction",
            "description": "Learn what modular buildings are, how modular construction works, types of systems, the building process, costs, and benefits. Explore modular solutions from Mobile Modular.",
            "isPartOf": {"@id": "https://www.mobilemodular.com/#website"},
            "primaryImageOfPage": {"@id": "https://www.mobilemodular.com/blog/guide-to-modular-buildings#primaryimage"},
            "breadcrumb": {"@id": "https://www.mobilemodular.com/blog/guide-to-modular-buildings#breadcrumb"},
            "inLanguage": "en-US",
            "datePublished": "2025-01-15",
            "dateModified": "2026-02-16",
        },
        # 2. WebSite
        {
            "@type": "WebSite",
            "@id": "https://www.mobilemodular.com/#website",
            "url": "https://www.mobilemodular.com/",
            "name": "Mobile Modular",
            "description": "Mobile Modular provides modular building solutions including offices, classrooms, healthcare facilities, and portable storage nationwide.",
            "publisher": {"@id": "https://www.mobilemodular.com/#organization"},
            "inLanguage": "en-US",
        },
        # 3. Organization (Mobile Modular)
        {
            "@type": "Organization",
            "@id": "https://www.mobilemodular.com/#organization",
            "name": "Mobile Modular",
            "url": "https://www.mobilemodular.com/",
            "logo": {
                "@type": "ImageObject",
                "url": "https://www.mobilemodular.com/images/mobile-modular-logo.png",
                "width": 300,
                "height": 60,
            },
            "foundingDate": "1979",
            "founder": {
                "@type": "Person",
                "name": "Bob McGrath",
            },
            "parentOrganization": {
                "@type": "Corporation",
                "@id": "https://www.mobilemodular.com/#mcgrath-rentcorp",
                "name": "McGrath RentCorp",
                "url": "https://www.mgrc.com/",
                "tickerSymbol": "MGRC",
                "sameAs": [
                    "https://en.wikipedia.org/wiki/McGrath_RentCorp",
                    "https://www.linkedin.com/company/mcgrath-rentcorp",
                ],
            },
            "areaServed": {
                "@type": "Country",
                "name": "United States",
            },
            "knowsAbout": [
                "Modular construction",
                "Prefabricated buildings",
                "Off-site construction",
                "Relocatable buildings",
                "Portable classrooms",
                "Modular offices",
            ],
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
        # 5. Article
        {
            "@type": "Article",
            "@id": "https://www.mobilemodular.com/blog/guide-to-modular-buildings#article",
            "headline": "What Are Modular Buildings? The Complete Guide to Modular Construction",
            "description": "Comprehensive guide to modular buildings covering the modular construction definition, types of modular construction systems, the construction process from design to assembly, modular building design principles, benefits, challenges, and industry applications.",
            "isPartOf": {"@id": "https://www.mobilemodular.com/blog/guide-to-modular-buildings#webpage"},
            "mainEntityOfPage": {"@id": "https://www.mobilemodular.com/blog/guide-to-modular-buildings#webpage"},
            "image": {"@id": "https://www.mobilemodular.com/blog/guide-to-modular-buildings#primaryimage"},
            "author": {"@id": "https://www.mobilemodular.com/#organization"},
            "publisher": {"@id": "https://www.mobilemodular.com/#organization"},
            "datePublished": "2025-01-15",
            "dateModified": "2026-02-16",
            "inLanguage": "en-US",
            "wordCount": 3800,
            "keywords": "modular construction, what is modular construction, what are modular buildings, modular building design, modular construction systems, what is a modular building, modular construction definition, modular construction process",
            "about": about_entities,
            "mentions": mention_entities,
            "citation": [
                {
                    "@type": "Organization",
                    "name": "Modular Building Institute",
                    "url": "https://www.modular.org/",
                    "sameAs": "https://en.wikipedia.org/wiki/Modular_Building_Institute",
                },
                {
                    "@type": "Report",
                    "name": "Global Modular Construction Market Report",
                    "publisher": {
                        "@type": "Organization",
                        "name": "MarketsandMarkets",
                    },
                },
            ],
        },
        # 6. ImageObject
        {
            "@type": "ImageObject",
            "@id": "https://www.mobilemodular.com/blog/guide-to-modular-buildings#primaryimage",
            "url": "https://www.mobilemodular.com/images/blog/guide-to-modular-buildings-hero.jpg",
            "width": 1200,
            "height": 630,
            "caption": "Modular building modules being manufactured in a climate-controlled factory and assembled on-site with crane placement",
        },
        # 7. FAQPage
        {
            "@type": "FAQPage",
            "@id": "https://www.mobilemodular.com/blog/guide-to-modular-buildings#faq",
            "mainEntity": faq_schema_items,
            "isPartOf": {"@id": "https://www.mobilemodular.com/blog/guide-to-modular-buildings#webpage"},
        },
        # 8. DefinedTerm — Modular Construction
        {
            "@type": "DefinedTerm",
            "@id": "https://www.mobilemodular.com/blog/guide-to-modular-buildings#defined-modular-construction",
            "name": "Modular Construction",
            "description": "A process in which a building is constructed off-site, under controlled plant conditions, using the same materials and designing to the same codes and standards as conventionally built facilities — but in roughly half the time.",
            "sameAs": [
                "https://en.wikipedia.org/wiki/Modular_building",
                "https://www.wikidata.org/wiki/Q1781867",
            ],
            "inDefinedTermSet": {
                "@type": "DefinedTermSet",
                "name": "Construction Methods",
            },
        },
        # 9. DefinedTerm — Modular Building
        {
            "@type": "DefinedTerm",
            "@id": "https://www.mobilemodular.com/blog/guide-to-modular-buildings#defined-modular-building",
            "name": "Modular Building",
            "description": "A prefabricated structure built in sections (modules) at a manufacturing facility, transported to a construction site, and assembled on a permanent or temporary foundation. Meets the same building codes as conventional construction.",
            "sameAs": [
                "https://en.wikipedia.org/wiki/Modular_building",
                "https://www.wikidata.org/wiki/Q1424667",
            ],
            "inDefinedTermSet": {
                "@type": "DefinedTermSet",
                "name": "Building Types",
            },
        },
        # 10. DefinedTerm — DfMA
        {
            "@type": "DefinedTerm",
            "@id": "https://www.mobilemodular.com/blog/guide-to-modular-buildings#defined-dfma",
            "name": "Design for Manufacture and Assembly (DfMA)",
            "description": "A design methodology that optimizes building designs specifically for factory production and efficient on-site assembly, accounting for transportation limits, structural integrity during transit, and inter-module connection requirements.",
            "sameAs": [
                "https://en.wikipedia.org/wiki/Design_for_manufacturability",
                "https://www.wikidata.org/wiki/Q1200844",
            ],
            "inDefinedTermSet": {
                "@type": "DefinedTermSet",
                "name": "Design Methodologies",
            },
        },
    ],
}

# Write the schema
schema_json = json.dumps(schema, indent=2, ensure_ascii=False)

with open("output/final_schema.json", "w") as f:
    f.write(schema_json)

# Also save TextRazor entities for reference
tr_export = []
for e in unique_entities[:30]:
    tr_export.append({
        "entityId": e.get("entityId", ""),
        "matchedText": e.get("matchedText", ""),
        "relevanceScore": round(e.get("relevanceScore", 0), 4),
        "confidenceScore": round(e.get("confidenceScore", 0), 4),
        "wikiLink": e.get("wikiLink", ""),
        "wikidataId": e.get("wikidataId", ""),
        "freebaseTypes": e.get("freebaseTypes", [])[:5],
    })
with open("output/final_textrazor_entities.json", "w") as f:
    json.dump(tr_export, f, indent=2)

print(f"\n  Schema @graph nodes: {len(schema['@graph'])}")
print(f"  'about' entities: {len(about_entities)}")
print(f"  'mentions' entities: {len(mention_entities)}")
print(f"  FAQ items: {len(faq_schema_items)}")
print(f"  DefinedTerms: 3")
print(f"\n  SAVED: output/final_schema.json")
print(f"  SAVED: output/final_textrazor_entities.json")
