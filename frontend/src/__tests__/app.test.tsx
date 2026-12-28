import { describe, it, expect } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { LandingPage } from '../pages/LandingPage';
import { Badge, ProgressBar, AlertBanner, EmptyState } from '../components/ui';
import { ThemeProvider, ThemeToggle } from '../hooks/useTheme';

describe('UI Components', () => {
  it('renders LandingPage with primary CTA and feature cards', () => {
    render(
      <ThemeProvider>
        <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
          <LandingPage />
        </BrowserRouter>
      </ThemeProvider>
    );
    expect(
      screen.getByRole('heading', { name: /Adaptive Learning and Intelligent Education Platform/i })
    ).toBeInTheDocument();
    expect(screen.getByText(/Get Started/i)).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /Smart RAG Categorization/i })).toBeInTheDocument();
  });

  it('renders Badge, ProgressBar, AlertBanner, and EmptyState correctly', () => {
    render(
      <div>
        <Badge variant="success">Mastered</Badge>
        <ProgressBar value={75} showLabel />
        <AlertBanner type="warning" title="Notice" message="Feasibility alert" />
        <EmptyState title="No items" description="Add something to begin." />
      </div>
    );
    expect(screen.getByText('Mastered')).toBeInTheDocument();
    expect(screen.getByText('75%')).toBeInTheDocument();
    expect(screen.getByRole('alert')).toHaveTextContent('Feasibility alert');
    expect(screen.getByText('No items')).toBeInTheDocument();
  });

  it('defaults to dark glass Bento theme and toggles light/dark with persistence', () => {
    localStorage.removeItem('alep_theme');
    document.documentElement.classList.remove('dark');
    render(
      <ThemeProvider>
        <ThemeToggle showLabel />
      </ThemeProvider>
    );
    expect(document.documentElement.classList.contains('dark')).toBe(true);

    const lightBtn = screen.getByRole('button', { name: /switch to light mode/i });
    fireEvent.click(lightBtn);
    expect(document.documentElement.classList.contains('dark')).toBe(false);
    expect(localStorage.getItem('alep_theme')).toBe('light');

    const darkBtn = screen.getByRole('button', { name: /switch to dark mode/i });
    fireEvent.click(darkBtn);
    expect(document.documentElement.classList.contains('dark')).toBe(true);
    expect(localStorage.getItem('alep_theme')).toBe('dark');
  });
});
