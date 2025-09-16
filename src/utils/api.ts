const API_BASE_URL = 'http://localhost:9084';

export async function initiateUpload() {
  const response = await fetch(`${API_BASE_URL}/initiate-upload`, {
    method: 'POST',
  });
  if (!response.ok) {
    throw new Error('Failed to initiate upload');
  }
  return response.json();
}

export async function uploadChunk(uploadId: string, chunk: Blob, index: number) {
  const response = await fetch(`${API_BASE_URL}/upload-chunk?uploadId=${uploadId}&chunkIndex=${index}`, {
    method: 'POST',
    body: chunk,
    headers: {
      'Content-Type': 'application/octet-stream',
    },
  });
  if (!response.ok) {
    throw new Error(`Failed to upload chunk ${index}`);
  }
  return response.json();
}

export async function finalizeUpload(uploadId: string, fileName: string, conversationData: any) {
  const response = await fetch(`${API_BASE_URL}/finalize-upload`, {
    method: 'POST',
    body: JSON.stringify({ uploadId, fileName, conversationData }),
    headers: {
      'Content-Type': 'application/json',
    },
  });
  if (!response.ok) {
    throw new Error('Failed to finalize upload');
  }
  return response.json();
}