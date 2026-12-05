"""
Meridian Bank - Open Banking Automated Test Suite Runner
Runs end-to-end API contract tests, security validation, and rate limit verification using Python unittest.
"""

import sys
import unittest

def main():
    print("=" * 75)
    print("  RUNNING OPEN BANKING API GATEWAY & DEVELOPER PORTAL TEST SUITE")
    print("  Mandatory Endpoints: 21 (Consents, Accounts, Payments, Events)")
    print("  Security Profiles:   FAPI 1.0 Advanced, OAuth 2.0 PKCE, PAR, JWKS")
    print("  Governance Checks:   Idempotency, Token Bucket, Error Taxonomy, SLA")
    print("=" * 75)

    loader = unittest.TestLoader()
    suite = loader.discover("tests/api-contract-tests", pattern="test_*.py")
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    if result.wasSuccessful():
        print("\n" + "=" * 75)
        print("  [SUCCESS] All Open Banking API tests PASSED (100% Conformance)")
        print(f"  Tests run: {result.testsRun}, Errors: {len(result.errors)}, Failures: {len(result.failures)}")
        print("=" * 75)
        sys.exit(0)
    else:
        print("\n" + "=" * 75)
        print(f"  [FAILURE] Tests failed! Errors: {len(result.errors)}, Failures: {len(result.failures)}")
        print("=" * 75)
        sys.exit(1)

if __name__ == "__main__":
    main()
