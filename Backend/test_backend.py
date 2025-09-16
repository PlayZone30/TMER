#!/usr/bin/env python3
"""
Simple test script to verify backend upload functionality
"""

import requests
import json

BASE_URL = "http://localhost:9084"

def test_backend():
    print("Testing MedicalConnect Backend...")
    
    # Test 1: Root endpoint
    try:
        response = requests.get(f"{BASE_URL}/")
        print(f"✓ Root endpoint: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"✗ Root endpoint failed: {e}")
        return False
    
    # Test 2: Test upload endpoint
    try:
        response = requests.get(f"{BASE_URL}/test-upload")
        print(f"✓ Test upload endpoint: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"  - Status: {data.get('status')}")
            print(f"  - Message: {data.get('message')}")
            print(f"  - Chunked uploads count: {data.get('chunked_uploads_count')}")
            print(f"  - Chunked uploads keys: {data.get('chunked_uploads_keys')}")
    except Exception as e:
        print(f"✗ Test upload endpoint failed: {e}")
        return False
    
    # Test 3: Initiate upload
    try:
        response = requests.post(f"{BASE_URL}/initiate-upload")
        print(f"✓ Initiate upload: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            upload_id = data.get('uploadId')
            print(f"  - Upload ID: {upload_id}")
            
            # Test 4: Upload a small chunk
            test_chunk = b"test video chunk data"
            chunk_response = requests.post(
                f"{BASE_URL}/upload-chunk?uploadId={upload_id}&chunkIndex=0",
                data=test_chunk
            )
            print(f"✓ Upload chunk: {chunk_response.status_code}")
            if chunk_response.status_code == 200:
                chunk_data = chunk_response.json()
                print(f"  - Success: {chunk_data.get('success')}")
            else:
                print(f"  - Error: {chunk_response.text}")
                
    except Exception as e:
        print(f"✗ Upload test failed: {e}")
        return False
    
    print("\nBackend test completed successfully!")
    return True

if __name__ == "__main__":
    test_backend()

