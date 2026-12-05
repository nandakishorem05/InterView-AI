import { describe, expect, it } from 'vitest';
import { extractErrorMessage } from './api/client';

describe('API error formatter', () => {
  it('extracts structured backend error details and recovery steps', () => {
    const err = {
      response: {
        data: {
          detail: {
            code: 'OLLAMA_NOT_RUNNING',
            message: 'Ollama is offline.',
            recovery_steps: ['Run ollama serve'],
          },
        },
      },
    };
    const formatted = extractErrorMessage(err);
    expect(formatted.code).toBe('OLLAMA_NOT_RUNNING');
    expect(formatted.message).toBe('Ollama is offline.');
    expect(formatted.recoverySteps).toEqual(['Run ollama serve']);
  });

  it('handles network disconnect cleanly', () => {
    const formatted = extractErrorMessage({ code: 'ERR_NETWORK', message: 'Network Error' });
    expect(formatted.code).toBe('BACKEND_UNAVAILABLE');
    expect(formatted.recoverySteps.length).toBeGreaterThan(0);
  });
});
