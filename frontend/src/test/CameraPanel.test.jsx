import React from 'react';
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import CameraPanel from '../components/CameraPanel';
import * as emotionService from '../services/emotionService';

describe('CameraPanel Component', () => {
  let mockStream;
  let mockTrack;

  beforeEach(() => {
    mockTrack = {
      stop: vi.fn(),
      kind: 'video',
    };
    mockStream = {
      getTracks: vi.fn(() => [mockTrack]),
    };

    // Mock navigator.mediaDevices.getUserMedia
    Object.defineProperty(global.navigator, 'mediaDevices', {
      value: {
        getUserMedia: vi.fn().mockResolvedValue(mockStream),
      },
      writable: true,
      configurable: true,
    });

    // Mock HTMLMediaElement.prototype.play
    window.HTMLMediaElement.prototype.play = vi.fn().mockResolvedValue(undefined);
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('renders webcam idle placeholder when initially loaded', () => {
    render(<CameraPanel apiMode="live" />);
    expect(screen.getByText('Webcam is currently off')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /enable camera/i })).toBeInTheDocument();
    expect(screen.getByText(/upload photo/i)).toBeInTheDocument();
  });

  it('starts webcam, attaches stream to video.srcObject, and calls play()', async () => {
    const { container } = render(<CameraPanel apiMode="live" />);
    const video = container.querySelector('video');
    expect(video).toBeInTheDocument();
    expect(video).toHaveStyle({ display: 'none' });

    const enableBtn = screen.getByRole('button', { name: /enable camera/i });
    fireEvent.click(enableBtn);

    await waitFor(() => {
      expect(navigator.mediaDevices.getUserMedia).toHaveBeenCalled();
      expect(video.srcObject).toBe(mockStream);
      expect(video).toHaveStyle({ display: 'block' });
      expect(window.HTMLMediaElement.prototype.play).toHaveBeenCalled();
    });

    expect(screen.getByRole('button', { name: /turn off camera/i })).toBeInTheDocument();
  });

  it('disables capture button until video metadata is loaded with non-zero dimensions', async () => {
    const { container } = render(<CameraPanel apiMode="live" />);
    const video = container.querySelector('video');

    fireEvent.click(screen.getByRole('button', { name: /enable camera/i }));

    await waitFor(() => {
      expect(video.srcObject).toBe(mockStream);
    });

    // Before metadata is loaded, button should indicate starting camera and be disabled
    const captureBtn = screen.getByRole('button', { name: /starting camera/i });
    expect(captureBtn).toBeDisabled();

    // Trigger metadata loaded
    Object.defineProperty(video, 'videoWidth', { value: 640, configurable: true });
    Object.defineProperty(video, 'videoHeight', { value: 480, configurable: true });
    Object.defineProperty(video, 'readyState', { value: 4, configurable: true });

    fireEvent.loadedMetadata(video);

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /capture & estimate mood/i })).not.toBeDisabled();
    });
  });

  it('stops camera, stops all media tracks, and resets video.srcObject', async () => {
    const { container } = render(<CameraPanel apiMode="live" />);
    const video = container.querySelector('video');

    fireEvent.click(screen.getByRole('button', { name: /enable camera/i }));

    await waitFor(() => {
      expect(video.srcObject).toBe(mockStream);
    });

    fireEvent.click(screen.getByRole('button', { name: /turn off camera/i }));

    expect(mockTrack.stop).toHaveBeenCalled();
    expect(video.srcObject).toBeNull();
    expect(video).toHaveStyle({ display: 'none' });
    expect(screen.getByText('Webcam is currently off')).toBeInTheDocument();
  });

  it('handles capture snapshot and sends to emotion service', async () => {
    const mockEstimate = vi.spyOn(emotionService, 'estimateEmotionFromImage').mockResolvedValue({
      emotion: 'happy',
      confidence: 0.85,
      status: 'success',
      note: 'Facial-expression estimates are approximate.',
      requiresManualSelection: false,
    });

    const onDetected = vi.fn();
    const { container } = render(<CameraPanel apiMode="live" onEmotionDetected={onDetected} />);
    const video = container.querySelector('video');
    const canvas = container.querySelector('canvas');

    // Mock canvas methods
    const mockCtx = {
      drawImage: vi.fn(),
    };
    canvas.getContext = vi.fn(() => mockCtx);
    canvas.toBlob = vi.fn((callback) => {
      callback(new Blob(['mock-img'], { type: 'image/jpeg' }));
    });

    fireEvent.click(screen.getByRole('button', { name: /enable camera/i }));

    await waitFor(() => {
      expect(video.srcObject).toBe(mockStream);
    });

    Object.defineProperty(video, 'videoWidth', { value: 640, configurable: true });
    Object.defineProperty(video, 'videoHeight', { value: 480, configurable: true });
    Object.defineProperty(video, 'readyState', { value: 4, configurable: true });
    fireEvent.loadedMetadata(video);

    const captureBtn = await screen.findByRole('button', { name: /capture & estimate mood/i });
    fireEvent.click(captureBtn);

    await waitFor(() => {
      expect(mockCtx.drawImage).toHaveBeenCalledWith(video, 0, 0, 640, 480);
      expect(mockEstimate).toHaveBeenCalled();
      expect(onDetected).toHaveBeenCalledWith(expect.objectContaining({ emotion: 'happy' }));
    });

    expect(screen.getByText(/estimated mood: happy/i)).toBeInTheDocument();
  });

  it('displays AI suggestion banner when prediction returns low_confidence with valid mood', async () => {
    vi.spyOn(emotionService, 'estimateEmotionFromImage').mockResolvedValue({
      emotion: 'neutral',
      confidence: 0.28,
      status: 'low_confidence',
      note: 'Facial expression confidence is low (28%). AI suggests \'neutral\'.',
      requiresManualSelection: true,
    });

    const onDetected = vi.fn();
    const { container } = render(<CameraPanel apiMode="live" onEmotionDetected={onDetected} />);
    const video = container.querySelector('video');
    const canvas = container.querySelector('canvas');

    const mockCtx = { drawImage: vi.fn() };
    canvas.getContext = vi.fn(() => mockCtx);
    canvas.toBlob = vi.fn((callback) => {
      callback(new Blob(['mock-img'], { type: 'image/jpeg' }));
    });

    fireEvent.click(screen.getByRole('button', { name: /enable camera/i }));
    await waitFor(() => {
      expect(video.srcObject).toBe(mockStream);
    });

    Object.defineProperty(video, 'videoWidth', { value: 640, configurable: true });
    Object.defineProperty(video, 'videoHeight', { value: 480, configurable: true });
    Object.defineProperty(video, 'readyState', { value: 4, configurable: true });
    fireEvent.loadedMetadata(video);

    const captureBtn = await screen.findByRole('button', { name: /capture & estimate mood/i });
    fireEvent.click(captureBtn);

    await waitFor(() => {
      expect(onDetected).toHaveBeenCalledWith(expect.objectContaining({
        emotion: 'neutral',
        status: 'low_confidence',
      }));
    });

    expect(screen.getByText(/ai suggestion: neutral/i)).toBeInTheDocument();
    expect(screen.getByText(/confidence: 28%/i)).toBeInTheDocument();
  });
});
