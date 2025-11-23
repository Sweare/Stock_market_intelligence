"""
Script to import data from various sources
"""
import sys
import os
import argparse

# Add backend directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from database import SessionLocal
from services.data_processor import import_trades_from_source

def main():
    parser = argparse.ArgumentParser(description='Import Congressional trading data')
    parser.add_argument(
        'source',
        choices=['finnhub', 'fmp', 'senate_edgar', 'house_clerk', 'all'],
        help='Data source to import from'
    )

    args = parser.parse_args()

    db = SessionLocal()

    try:
        if args.source == 'all':
            sources = ['finnhub', 'fmp']  # Start with API sources
            for source in sources:
                print(f"\n{'='*50}")
                print(f"Importing from {source}...")
                print('='*50)
                stats = import_trades_from_source(db, source)
                print(f"\nResults for {source}:")
                print(f"  Total: {stats['total']}")
                print(f"  Created: {stats['created']}")
                print(f"  Duplicates: {stats['duplicates']}")
                print(f"  Errors: {stats['errors']}")
        else:
            print(f"Importing from {args.source}...")
            stats = import_trades_from_source(db, args.source)
            print(f"\nResults:")
            print(f"  Total: {stats['total']}")
            print(f"  Created: {stats['created']}")
            print(f"  Duplicates: {stats['duplicates']}")
            print(f"  Errors: {stats['errors']}")

    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

    finally:
        db.close()

if __name__ == "__main__":
    main()
