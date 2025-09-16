import { useRef, useState } from 'react';
import { useToast } from '@/hooks/use-toast';

interface RecordingData {
  videoBlob: Blob | null;
  conversationData: ConversationData;
}

interface ConversationEntry {
  userInput: string;
  systemResponse: string;
  timestamp: string;
}

interface ConversationData {
  questions: ConversationEntry[];
  metadata: {
    startTime: string;
    endTime: string;
    language: string;
    gender: string;
    videoPath?: string;
  };
}

import { initiateUpload, uploadChunk, finalizeUpload } from '@/utils/api';

export const useSessionRecording = () => {
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioContextRef = useRef<AudioContext | null>(null);
  const destinationNodeRef = useRef<MediaStreamAudioDestinationNode | null>(null);
  const [isRecording, setIsRecording] = useState(false);
  const [recordingStartTime, setRecordingStartTime] = useState<number>(0);
  const [conversationData, setConversationData] = useState<ConversationData>({
    questions: [],
    metadata: {
      startTime: '',
      endTime: '',
      language: '',
      gender: '',
    },
  });
  const uploadIdRef = useRef<string | null>(null);
  const chunkIndexRef = useRef(0);
  
  // --- FIX: Add a ref to track all upload promises ---
  const uploadPromisesRef = useRef<Promise<any>[]>([]);
  
  const { toast } = useToast();

  // Audio mixing system for capturing both user and AI audio
  const initializeAudioMixer = async (userStream: MediaStream) => {
    try {
      // Create audio context for mixing
      const audioContext = new AudioContext({ sampleRate: 48000 });
      audioContextRef.current = audioContext;
      
      // Create destination node for the mixed audio
      const destinationNode = audioContext.createMediaStreamDestination();
      destinationNodeRef.current = destinationNode;
      
      // Get user's audio track and connect it to the destination
      const userAudioTrack = userStream.getAudioTracks()[0];
      if (userAudioTrack) {
        const userSource = audioContext.createMediaStreamSource(userStream);
        userSource.connect(destinationNode);
        console.log('Connected user audio to mixing stream');
      }
      
      // Return the mixed audio track
      return destinationNode.stream.getAudioTracks()[0];
    } catch (error) {
      console.error('Error creating audio mixing stream:', error);
      throw error;
    }
  };

  // Function to add AI audio to the recording stream
  const addAIAudioToRecording = async (base64Audio: string) => {
    const audioContext = audioContextRef.current;
    const destinationNode = destinationNodeRef.current;

    if (!audioContext || !destinationNode) {
      console.warn('Audio context not ready for AI audio mixing');
      return;
    }

    try {
      // --- START OF FINAL FIX ---

      // 1. Decode base64 and convert raw PCM16 data to Float32 data.
      // This part is correct from the previous step. The resulting
      // float32Data is at the AI's original sample rate (24000Hz).
      const binaryString = window.atob(base64Audio);
      const bytes = new Uint8Array(binaryString.length);
      for (let i = 0; i < binaryString.length; i++) {
        bytes[i] = binaryString.charCodeAt(i);
      }
      const pcm16Data = new Int16Array(bytes.buffer);
      const float32Data = new Float32Array(pcm16Data.length);
      for (let i = 0; i < float32Data.length; i++) {
        float32Data[i] = pcm16Data[i] / 32768.0;
      }

      // 2. UPSAMPLE THE AUDIO from 24kHz to 48kHz.
      // Our AudioContext runs at 48000Hz. We must convert the 24000Hz AI audio
      // to match it before mixing. We do this by duplicating each sample.
      const targetSampleRate = audioContext.sampleRate; // This is 48000
      const originalSampleRate = 24000;
      const ratio = targetSampleRate / originalSampleRate; // Should be 2

      const upsampledLength = float32Data.length * ratio;
      const upsampledFloat32Data = new Float32Array(upsampledLength);

      for (let i = 0; i < float32Data.length; i++) {
        const sample = float32Data[i];
        // Duplicate the sample 'ratio' times. For 24k->48k, this loop runs twice.
        for (let j = 0; j < ratio; j++) {
            upsampledFloat32Data[i * ratio + j] = sample;
        }
      }
      
      console.log(`Upsampled AI audio from ${float32Data.length} to ${upsampledLength} samples.`);

      // 3. Manually create an AudioBuffer using the upsampled data
      // and the context's target sample rate.
      const audioBuffer = audioContext.createBuffer(
        1, // Number of channels (mono)
        upsampledFloat32Data.length, // The new, longer length
        targetSampleRate // The target sample rate (48000Hz)
      );

      // 4. Copy our new upsampled data into the AudioBuffer
      audioBuffer.copyToChannel(upsampledFloat32Data, 0);
      
      // --- END OF FINAL FIX ---

      // Now, use the correctly created and resampled buffer
      const source = audioContext.createBufferSource();
      source.buffer = audioBuffer;

      // Connect the audio source to two destinations:
      // 1. The destination node, which is part of the recording stream.
      source.connect(destinationNode);

      // 2. The main context destination, so the user can hear it through speakers.
      source.connect(audioContext.destination);

      // Start playing
      source.start();

      console.log('AI audio upsampled and successfully mixed into recording stream.');
    } catch (error) {
      console.error('Error processing AI audio for recording:', error);
    }
  };

  const startRecording = async (stream: MediaStream, language: string, gender: string) => {
    try {
      if (!stream) {
        throw new Error("A valid MediaStream must be provided to start recording.");
      }
      
      // --- FIX: Reset the promises array on each new recording ---
      uploadPromisesRef.current = [];

      const { uploadId } = await initiateUpload();
      uploadIdRef.current = uploadId;
      chunkIndexRef.current = 0;

      // Initialize conversation data
      setConversationData({
        questions: [],
        metadata: {
          startTime: new Date().toISOString(),
          endTime: '',
          language,
          gender,
        },
      });

      // Initialize the audio mixer and get the mixed audio track
      const mixedAudioTrack = await initializeAudioMixer(stream);
      
      // Get the video track from the original stream
      const videoTrack = stream.getVideoTracks()[0];

      // Create the final stream for the MediaRecorder
      const finalStream = new MediaStream();
      
      if (videoTrack) {
        finalStream.addTrack(videoTrack);
        console.log('Video track added to the final recording stream.');
      } else {
        console.warn('No video track found in the provided stream.');
      }

      if (mixedAudioTrack) {
        finalStream.addTrack(mixedAudioTrack);
        console.log('Mixed audio track added to the final recording stream.');
      } else {
        throw new Error('Audio mixing failed, no audio track available.');
      }

      // Create MediaRecorder with the final stream
      const options = {
        mimeType: 'video/webm;codecs=vp8,opus',
        videoBitsPerSecond: 2500000,
        audioBitsPerSecond: 128000
      };

      const mediaRecorder = new MediaRecorder(finalStream, options);
      mediaRecorderRef.current = mediaRecorder;

      // Handle data available event
      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0 && uploadIdRef.current) {
          try {
            const chunk = event.data;
            const index = chunkIndexRef.current;
            console.log(`Recording chunk ${index}: ${chunk.size} bytes`);
            
            // --- FIX: Create the upload promise and add it to our tracking array ---
            const uploadPromise = uploadChunk(uploadIdRef.current, chunk, index);
            uploadPromisesRef.current.push(uploadPromise);

            // Add a catch to the individual promise to prevent unhandled rejection errors
            // The final Promise.all will still fail if any chunk fails.
            uploadPromise.catch(error => {
                console.error(`Error uploading chunk ${index}:`, error);
                // Optionally, show a toast for a failed chunk
            });

            chunkIndexRef.current++;
          } catch (error) {
            console.error('Error during data available event:', error);
          }
        }
      };

      // Start recording
      mediaRecorder.start(10000); // 10 second chunks
      setIsRecording(true);
      setRecordingStartTime(Date.now());

      mediaRecorderRef.current = mediaRecorder;

      console.log('Recording started successfully with video and mixed audio.');

    } catch (error) {
      console.error('Error starting recording:', error);
      toast({
        title: "Recording Error",
        description: `Failed to start recording: ${error.message}`,
        variant: "destructive",
      });
    }
  };

  const addConversationEntry = (userInput: string, systemResponse: string) => {
    setConversationData(prev => ({
      ...prev,
      questions: [
        ...prev.questions,
        {
          userInput,
          systemResponse,
          timestamp: new Date().toISOString()
        }
      ]
    }));
  };

  const stopRecording = (): Promise<RecordingData> => {
    return new Promise((resolve, reject) => {
        const finalizeRecording = async () => {
            try {
                if (uploadIdRef.current) {
                    
                    // --- FIX: Wait for all pending chunk uploads to complete before finalizing ---
                    console.log(`Waiting for ${uploadPromisesRef.current.length} chunk uploads to finish...`);
                    await Promise.all(uploadPromisesRef.current);
                    console.log("All chunks have been uploaded successfully.");

                    const finalConversationData = {
                        ...conversationData,
                        metadata: {
                            ...conversationData.metadata,
                            endTime: new Date().toISOString(),
                        },
                    };
                    await finalizeUpload(uploadIdRef.current, `session_${uploadIdRef.current}.webm`, finalConversationData);
                    uploadIdRef.current = null;
                }

                if (audioContextRef.current && audioContextRef.current.state !== 'closed') {
                    await audioContextRef.current.close();
                    audioContextRef.current = null;
                }

                setIsRecording(false);
                resolve({ videoBlob: null, conversationData });
            } catch (error) {
                console.error("Error during recording finalization:", error);
                toast({
                    title: "Save Error",
                    description: "Failed to save the final recording.",
                    variant: "destructive"
                });
                reject(error);
            }
        };

        if (mediaRecorderRef.current && mediaRecorderRef.current.state === "recording") {
            mediaRecorderRef.current.onstop = finalizeRecording;
            console.log("Stopping recording...");
            mediaRecorderRef.current.stop();
        } else {
            console.log("No active recording to stop, finalizing directly.");
            finalizeRecording();
        }
    });
  };

  return {
    isRecording,
    startRecording,
    stopRecording,
    addConversationEntry,
    addAIAudioToRecording,
    conversationData,
  };
};