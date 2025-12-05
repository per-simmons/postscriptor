#!/usr/bin/env python3
"""Debug recent generation attempts"""
import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

supabase = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_SERVICE_ROLE_KEY")
)

# Check processing_jobs
print("=== PROCESSING JOBS (most recent first) ===")
jobs = supabase.table("processing_jobs").select("*").order("created_at", desc=True).limit(5).execute()
for job in jobs.data:
    print(f"\nJob ID: {job['id']}")
    print(f"  Status: {job['status']}")
    print(f"  Post Title: {job.get('post_title', 'N/A')}")
    print(f"  Error: {job.get('error_message', 'None')}")
    print(f"  Created: {job['created_at']}")

# Check social_posts
print("\n\n=== SOCIAL POSTS (most recent first) ===")
posts = supabase.table("social_posts").select("*").order("created_at", desc=True).limit(5).execute()
print(f"Total posts: {len(posts.data)}")
for post in posts.data:
    print(f"\nPost ID: {post['id']}")
    print(f"  Status: {post['status']}")
    print(f"  Slides: {len(post.get('base_slides', []))}")
    print(f"  Created: {post['created_at']}")
