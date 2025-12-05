#!/usr/bin/env python3
"""Check for social posts in Supabase"""
import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

supabase = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_SERVICE_ROLE_KEY")
)

# Check social_posts table
result = supabase.table("social_posts").select("*").execute()

print(f"Total posts in database: {len(result.data)}")
print(f"\nPosts:")
for post in result.data:
    print(f"  - ID: {post['id']}")
    print(f"    Status: {post['status']}")
    print(f"    Slides count: {len(post.get('base_slides', []))}")
    print(f"    Created: {post['created_at']}")
    print()
