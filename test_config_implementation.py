#!/usr/bin/env python3
"""
Test script for domain-agnostic configuration system.

Tests:
1. Config loading and validation
2. ContentAnalyzer initialization
3. Multi-domain support
4. Error handling
"""

import sys
from pathlib import Path

# Add python directory to path
sys.path.insert(0, str(Path(__file__).parent / 'python'))

def test_config_loading():
    """Test loading domain configurations."""
    print("=" * 60)
    print("TEST 1: Config Loading and Validation")
    print("=" * 60)

    from embeddings.config import DomainConfig

    # Test 1a: Load default config
    print("\n1a. Loading default config...")
    try:
        default_config = DomainConfig.get_default()
        print(f"   ✅ Default config loaded: {default_config.get_display_name()}")
        print(f"      Domain: {default_config.get_domain_name()}")
        print(f"      Version: {default_config.get_version()}")
    except Exception as e:
        print(f"   ❌ Failed to load default config: {e}")
        return False

    # Test 1b: Load specific configs
    test_configs = [
        'configs/domains/addiction_treatment.yaml',
        'configs/domains/ecommerce.yaml',
        'configs/domains/real_estate.yaml',
        'configs/domains/education.yaml'
    ]

    print("\n1b. Loading specific domain configs...")
    loaded_configs = {}
    for config_path in test_configs:
        try:
            config = DomainConfig.load(config_path)
            loaded_configs[config.get_domain_name()] = config
            print(f"   ✅ {config.get_display_name()}")
            print(f"      Entities: {len(config.get_entities())} categories")
            print(f"      Topics: {len(config.get_topics())} categories")
            print(f"      Questions: {len(config.get_questions())} items")
        except Exception as e:
            print(f"   ❌ Failed to load {config_path}: {e}")
            return False

    # Test 1c: Validate config structure
    print("\n1c. Validating config structure...")
    for domain_name, config in loaded_configs.items():
        try:
            # Get all config sections
            entities = config.get_entities()
            topics = config.get_topics()
            questions = config.get_questions()
            patterns = config.get_citation_patterns()
            matching = config.get_matching_config()
            prompts = config.get_gpt_prompts()
            quality = config.get_quality_thresholds()

            print(f"   ✅ {domain_name}:")
            print(f"      - Entities: {sum(len(v) for v in entities.values())} total")
            print(f"      - Topics: {sum(len(v) for v in topics.values())} total")
            print(f"      - Citation patterns: {len(patterns)}")
            print(f"      - Matching fields: {len(matching.get('profile_fields', {}))}")
        except Exception as e:
            print(f"   ❌ Validation failed for {domain_name}: {e}")
            return False

    return True


def test_analyzer_initialization():
    """Test ContentAnalyzer initialization without API calls."""
    print("\n" + "=" * 60)
    print("TEST 2: ContentAnalyzer Initialization (Mock)")
    print("=" * 60)

    from embeddings.config import DomainConfig
    from embeddings.analyzer import ContentAnalyzer

    # Test 2a: Create analyzer with default config
    print("\n2a. Creating analyzer with default config...")
    try:
        config = DomainConfig.get_default()
        analyzer = ContentAnalyzer(config)
        print(f"   ✅ Analyzer created for: {config.get_display_name()}")
        print(f"      Has config: {analyzer.config is not None}")
        print(f"      Has client: {analyzer.client is not None}")
    except Exception as e:
        print(f"   ❌ Failed to create analyzer: {e}")
        return False

    # Test 2b: Create analyzers for each domain
    print("\n2b. Creating analyzers for multiple domains...")
    domains = ['ecommerce', 'real_estate', 'education']

    for domain_name in domains:
        try:
            config = DomainConfig.load(f'configs/domains/{domain_name}.yaml')
            analyzer = ContentAnalyzer(config)
            print(f"   ✅ {config.get_display_name()}")
        except Exception as e:
            print(f"   ❌ Failed for {domain_name}: {e}")
            return False

    return True


def test_config_data_integrity():
    """Test that config data matches expected structure."""
    print("\n" + "=" * 60)
    print("TEST 3: Config Data Integrity")
    print("=" * 60)

    from embeddings.config import DomainConfig

    # Test addiction_treatment config has expected data
    print("\n3a. Verifying addiction_treatment config...")
    try:
        config = DomainConfig.load('configs/domains/addiction_treatment.yaml')
        entities = config.get_entities()

        # Check for expected entity categories
        expected_categories = [
            'organizations', 'treatment_modalities', 'medications',
            'conditions', 'concepts', 'levels_of_care'
        ]

        for category in expected_categories:
            if category in entities:
                print(f"   ✅ {category}: {len(entities[category])} entities")
            else:
                print(f"   ❌ Missing category: {category}")
                return False

        # Check for expected entities
        if 'SAMHSA Substance Abuse Mental Health Services Administration' in entities['organizations']:
            print(f"   ✅ Found SAMHSA in organizations")
        else:
            print(f"   ❌ SAMHSA not found")
            return False

    except Exception as e:
        print(f"   ❌ Failed: {e}")
        return False

    # Test ecommerce config structure
    print("\n3b. Verifying ecommerce config...")
    try:
        config = DomainConfig.load('configs/domains/ecommerce.yaml')
        entities = config.get_entities()

        expected_categories = ['brands', 'categories', 'features', 'certifications']

        for category in expected_categories:
            if category in entities:
                print(f"   ✅ {category}: {len(entities[category])} entities")
            else:
                print(f"   ❌ Missing category: {category}")
                return False

    except Exception as e:
        print(f"   ❌ Failed: {e}")
        return False

    return True


def test_citation_patterns():
    """Test citation pattern loading."""
    print("\n" + "=" * 60)
    print("TEST 4: Citation Patterns")
    print("=" * 60)

    from embeddings.config import DomainConfig

    print("\n4a. Loading citation patterns from configs...")

    configs_to_test = {
        'addiction_treatment': ['definition', 'statistic', 'authoritative'],
        'ecommerce': ['specification', 'pricing', 'customer_proof'],
        'real_estate': ['property_specs', 'pricing_info', 'location_detail']
    }

    for domain, expected_patterns in configs_to_test.items():
        try:
            config = DomainConfig.load(f'configs/domains/{domain}.yaml')
            patterns = config.get_citation_patterns()

            print(f"\n   {config.get_display_name()}:")
            for pattern_name in expected_patterns:
                if pattern_name in patterns:
                    pattern_config = patterns[pattern_name]
                    print(f"   ✅ {pattern_name}:")
                    print(f"      Patterns: {len(pattern_config['patterns'])}")
                    print(f"      Weight: {pattern_config['weight']}")
                else:
                    print(f"   ❌ Missing pattern: {pattern_name}")

        except Exception as e:
            print(f"   ❌ Failed for {domain}: {e}")
            return False

    return True


def test_matching_config():
    """Test matching configuration loading."""
    print("\n" + "=" * 60)
    print("TEST 5: Matching Configuration")
    print("=" * 60)

    from embeddings.config import DomainConfig

    print("\n5a. Loading matching configs...")

    domains = ['addiction_treatment', 'ecommerce', 'real_estate', 'education']

    for domain_name in domains:
        try:
            config = DomainConfig.load(f'configs/domains/{domain_name}.yaml')
            matching = config.get_matching_config()

            print(f"\n   {config.get_display_name()}:")

            if 'profile_fields' in matching:
                profile_fields = matching['profile_fields']
                total_fields = sum(len(fields) for fields in profile_fields.values())
                print(f"   ✅ Profile fields: {len(profile_fields)} categories, {total_fields} total fields")

                # Show first category
                first_category = list(profile_fields.keys())[0]
                first_fields = profile_fields[first_category]
                print(f"      Example category '{first_category}': {len(first_fields)} fields")

                if first_fields:
                    field = first_fields[0]
                    print(f"      - {field['name']} ({field['type']}, weight={field['weight']})")
            else:
                print(f"   ⚠️  No matching config defined")

        except Exception as e:
            print(f"   ❌ Failed for {domain_name}: {e}")
            return False

    return True


def test_quality_thresholds():
    """Test quality threshold loading."""
    print("\n" + "=" * 60)
    print("TEST 6: Quality Thresholds")
    print("=" * 60)

    from embeddings.config import DomainConfig

    print("\n6a. Comparing quality thresholds across domains...")

    domains = ['addiction_treatment', 'ecommerce', 'real_estate', 'education']

    print(f"\n{'Domain':<20} {'Publish':<10} {'Words':<10} {'Entity':<10}")
    print("-" * 60)

    for domain_name in domains:
        try:
            config = DomainConfig.load(f'configs/domains/{domain_name}.yaml')
            quality = config.get_quality_thresholds()

            publish = quality.get('publish_ready_threshold', 'N/A')
            words = quality.get('min_word_count', 'N/A')
            entity = quality.get('entity_coverage_threshold', 'N/A')

            print(f"{config.get_display_name():<20} {publish:<10} {words:<10} {entity:<10}")

        except Exception as e:
            print(f"   ❌ Failed for {domain_name}: {e}")
            return False

    print("\n   ✅ All quality thresholds loaded successfully")
    return True


def test_error_handling():
    """Test error handling for invalid configs."""
    print("\n" + "=" * 60)
    print("TEST 7: Error Handling")
    print("=" * 60)

    from embeddings.config import DomainConfig

    # Test 7a: Non-existent file
    print("\n7a. Testing non-existent config file...")
    try:
        config = DomainConfig.load('configs/domains/nonexistent.yaml')
        print("   ❌ Should have raised FileNotFoundError")
        return False
    except FileNotFoundError:
        print("   ✅ Correctly raised FileNotFoundError")
    except Exception as e:
        print(f"   ❌ Wrong exception type: {type(e).__name__}")
        return False

    # Test 7b: Invalid YAML
    print("\n7b. Testing invalid YAML...")
    invalid_yaml_path = 'test_invalid.yaml'
    try:
        with open(invalid_yaml_path, 'w') as f:
            f.write("domain:\n  name: test\n  invalid yaml syntax ][")

        config = DomainConfig.load(invalid_yaml_path)
        print("   ❌ Should have raised YAMLError")
        return False
    except Exception as e:
        print(f"   ✅ Correctly raised error: {type(e).__name__}")
    finally:
        # Clean up
        import os
        if os.path.exists(invalid_yaml_path):
            os.remove(invalid_yaml_path)

    # Test 7c: Missing required field
    print("\n7c. Testing missing required field...")
    missing_field_path = 'test_missing_field.yaml'
    try:
        with open(missing_field_path, 'w') as f:
            f.write("""
domain:
  name: test
  display_name: Test
  version: 1.0.0
# Missing entities field
""")

        config = DomainConfig.load(missing_field_path)
        print("   ❌ Should have raised ValueError")
        return False
    except ValueError as e:
        print(f"   ✅ Correctly raised ValueError: {e}")
    finally:
        # Clean up
        import os
        if os.path.exists(missing_field_path):
            os.remove(missing_field_path)

    return True


def main():
    """Run all tests."""
    print("\n" + "🧪" * 30)
    print("DOMAIN-AGNOSTIC CONFIG SYSTEM - TEST SUITE")
    print("🧪" * 30 + "\n")

    tests = [
        ("Config Loading", test_config_loading),
        ("Analyzer Initialization", test_analyzer_initialization),
        ("Data Integrity", test_config_data_integrity),
        ("Citation Patterns", test_citation_patterns),
        ("Matching Config", test_matching_config),
        ("Quality Thresholds", test_quality_thresholds),
        ("Error Handling", test_error_handling),
    ]

    results = {}

    for test_name, test_func in tests:
        try:
            result = test_func()
            results[test_name] = result
        except Exception as e:
            print(f"\n❌ Test '{test_name}' crashed: {e}")
            import traceback
            traceback.print_exc()
            results[test_name] = False

    # Print summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60 + "\n")

    passed = sum(1 for v in results.values() if v)
    total = len(results)

    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")

    print(f"\n{'=' * 60}")
    print(f"Results: {passed}/{total} tests passed")
    print(f"{'=' * 60}\n")

    if passed == total:
        print("🎉 All tests passed!")
        return 0
    else:
        print("⚠️  Some tests failed")
        return 1


if __name__ == "__main__":
    exit(main())
