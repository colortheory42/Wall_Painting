"""
Stick Person Voice Generation
==============================
Simple breath-based vocalizations - no complex speech, just biological signals.
"""

import numpy as np
import pygame
from config import SAMPLE_RATE


def generate_stick_exhale():
    """
    Short exhale - sharp breath out.
    Used when: surprised, relieved, or transitioning states
    """
    duration = 0.25
    samples = int(SAMPLE_RATE * duration)
    t = np.linspace(0, duration, samples, False)
    
    # Filtered white noise (breath turbulence)
    noise = np.random.uniform(-1, 1, samples)
    
    # Sharp attack, smooth release (exhale envelope)
    attack = int(0.05 * samples)  # Quick start
    decay = samples - attack
    envelope = np.concatenate([
        np.linspace(0, 1, attack),
        np.exp(-t[attack:] * 8)  # Exponential decay
    ])
    
    # Low-pass filter for breath character (not pure noise)
    kernel_size = 30
    kernel = np.ones(kernel_size) / kernel_size
    noise = np.convolve(noise, kernel, mode='same')
    
    # Apply envelope
    breath = noise * envelope
    
    # Add slight pitch (vocal cord vibration at very end)
    vocal = 0.05 * np.sin(2 * np.pi * 120 * t) * np.exp(-t * 6)
    breath += vocal
    
    # Normalize
    breath = breath / np.max(np.abs(breath)) * 0.4
    audio = np.array(breath * 32767, dtype=np.int16)
    stereo = np.column_stack((audio, audio))
    
    return pygame.sndarray.make_sound(stereo)


def generate_stick_throat_click():
    """
    Dry throat click - glottal stop.
    Used when: hesitating, uncertain, or processing decision
    """
    duration = 0.08
    samples = int(SAMPLE_RATE * duration)
    t = np.linspace(0, duration, samples, False)
    
    # Very sharp impulse (click)
    click = np.exp(-t * 150) * np.sin(2 * np.pi * 400 * t)
    
    # Add harmonic (throat resonance)
    click += 0.3 * np.exp(-t * 120) * np.sin(2 * np.pi * 800 * t)
    
    # Tiny bit of noise (saliva texture)
    noise = np.random.uniform(-1, 1, samples) * 0.05
    noise *= np.exp(-t * 100)
    
    click += noise
    
    # Normalize (keep quiet - it's a subtle sound)
    click = click / np.max(np.abs(click)) * 0.25
    audio = np.array(click * 32767, dtype=np.int16)
    stereo = np.column_stack((audio, audio))
    
    return pygame.sndarray.make_sound(stereo)


def generate_stick_strain_hum():
    """
    Low strain hum - vocal effort.
    Used when: moving quickly, exerting, or stressed
    """
    duration = 0.4
    samples = int(SAMPLE_RATE * duration)
    t = np.linspace(0, duration, samples, False)
    
    # Low frequency hum (strained vocal cords)
    fundamental = 85  # Low male vocal range
    hum = np.sin(2 * np.pi * fundamental * t)
    
    # Add slight vibrato (tension)
    vibrato = 1 + 0.08 * np.sin(2 * np.pi * 5 * t)
    hum *= vibrato
    
    # Harmonics (throat resonance)
    hum += 0.3 * np.sin(2 * np.pi * fundamental * 2 * t)
    hum += 0.15 * np.sin(2 * np.pi * fundamental * 3 * t)
    
    # Breath noise (effort)
    noise = np.random.uniform(-1, 1, samples) * 0.08
    kernel_size = 40
    kernel = np.ones(kernel_size) / kernel_size
    noise = np.convolve(noise, kernel, mode='same')
    
    hum += noise
    
    # Envelope - crescendo (building effort)
    envelope = np.concatenate([
        np.linspace(0.6, 1.0, int(0.3 * samples)),
        np.ones(int(0.4 * samples)),
        np.linspace(1.0, 0, int(0.3 * samples))
    ])
    
    hum *= envelope
    
    # Normalize
    hum = hum / np.max(np.abs(hum)) * 0.35
    audio = np.array(hum * 32767, dtype=np.int16)
    stereo = np.column_stack((audio, audio))
    
    return pygame.sndarray.make_sound(stereo)


def generate_stick_breath_knock():
    """
    Soft breath knock - expelled air with slight vocal closure.
    Used when: settling down, acknowledging, or passive state
    """
    duration = 0.15
    samples = int(SAMPLE_RATE * duration)
    t = np.linspace(0, duration, samples, False)
    
    # Impulse (breath pulse)
    knock = np.exp(-t * 30) * np.sin(2 * np.pi * 180 * t)
    
    # Add breath turbulence
    noise = np.random.uniform(-1, 1, samples)
    kernel_size = 25
    kernel = np.ones(kernel_size) / kernel_size
    noise = np.convolve(noise, kernel, mode='same')
    noise *= np.exp(-t * 20)
    
    knock += noise * 0.4
    
    # Very soft envelope
    envelope = np.exp(-t * 12)
    knock *= envelope
    
    # Normalize (very quiet sound)
    knock = knock / np.max(np.abs(knock)) * 0.3
    audio = np.array(knock * 32767, dtype=np.int16)
    stereo = np.column_stack((audio, audio))
    
    return pygame.sndarray.make_sound(stereo)


def generate_all_stick_voices():
    """
    Generate all stick person vocalizations.
    Returns dict of sound effects.
    """
    return {
        'stick_exhale': generate_stick_exhale(),
        'stick_click': generate_stick_throat_click(),
        'stick_hum': generate_stick_strain_hum(),
        'stick_knock': generate_stick_breath_knock()
    }
