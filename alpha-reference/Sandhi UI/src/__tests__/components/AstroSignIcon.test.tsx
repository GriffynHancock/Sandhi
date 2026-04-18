import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { AstroSignIcon } from '../../components/AstroSignIcon';

describe('AstroSignIcon', () => {
  it('renders Aries icon correctly', () => {
    render(<AstroSignIcon sign="aries" />);
    const icon = screen.getByTitle('Aries');
    expect(icon).toBeInTheDocument();
    expect(icon).toHaveTextContent('♈');
  });

  it('renders Taurus icon correctly', () => {
    render(<AstroSignIcon sign="taurus" />);
    const icon = screen.getByTitle('Taurus');
    expect(icon).toBeInTheDocument();
    expect(icon).toHaveTextContent('♉');
  });

  it('renders Gemini icon correctly', () => {
    render(<AstroSignIcon sign="gemini" />);
    const icon = screen.getByTitle('Gemini');
    expect(icon).toBeInTheDocument();
    expect(icon).toHaveTextContent('♊');
  });

  it('renders Cancer icon correctly', () => {
    render(<AstroSignIcon sign="cancer" />);
    const icon = screen.getByTitle('Cancer');
    expect(icon).toBeInTheDocument();
    expect(icon).toHaveTextContent('♋');
  });

  it('renders Leo icon correctly', () => {
    render(<AstroSignIcon sign="leo" />);
    const icon = screen.getByTitle('Leo');
    expect(icon).toBeInTheDocument();
    expect(icon).toHaveTextContent('♌');
  });

  it('renders Virgo icon correctly', () => {
    render(<AstroSignIcon sign="virgo" />);
    const icon = screen.getByTitle('Virgo');
    expect(icon).toBeInTheDocument();
    expect(icon).toHaveTextContent('♍');
  });

  it('renders Libra icon correctly', () => {
    render(<AstroSignIcon sign="libra" />);
    const icon = screen.getByTitle('Libra');
    expect(icon).toBeInTheDocument();
    expect(icon).toHaveTextContent('♎');
  });

  it('renders Scorpio icon correctly', () => {
    render(<AstroSignIcon sign="scorpio" />);
    const icon = screen.getByTitle('Scorpio');
    expect(icon).toBeInTheDocument();
    expect(icon).toHaveTextContent('♏');
  });

  it('renders Sagittarius icon correctly', () => {
    render(<AstroSignIcon sign="sagittarius" />);
    const icon = screen.getByTitle('Sagittarius');
    expect(icon).toBeInTheDocument();
    expect(icon).toHaveTextContent('♐');
  });

  it('renders Capricorn icon correctly', () => {
    render(<AstroSignIcon sign="capricorn" />);
    const icon = screen.getByTitle('Capricorn');
    expect(icon).toBeInTheDocument();
    expect(icon).toHaveTextContent('♑');
  });

  it('renders Aquarius icon correctly', () => {
    render(<AstroSignIcon sign="aquarius" />);
    const icon = screen.getByTitle('Aquarius');
    expect(icon).toBeInTheDocument();
    expect(icon).toHaveTextContent('♒');
  });

  it('renders Pisces icon correctly', () => {
    render(<AstroSignIcon sign="pisces" />);
    const icon = screen.getByTitle('Pisces');
    expect(icon).toBeInTheDocument();
    expect(icon).toHaveTextContent('♓');
  });

  it('applies default size of 24px when no size prop is provided', () => {
    render(<AstroSignIcon sign="aries" />);
    const icon = screen.getByTitle('Aries');
    expect(icon).toHaveStyle({ width: '24px', height: '24px' });
  });

  it('applies custom size when size prop is provided', () => {
    render(<AstroSignIcon sign="leo" size={48} />);
    const icon = screen.getByTitle('Leo');
    expect(icon).toHaveStyle({ width: '48px', height: '48px' });
  });

  it('capitalizes sign name in title attribute', () => {
    render(<AstroSignIcon sign="sagittarius" />);
    const icon = screen.getByTitle('Sagittarius');
    expect(icon).toBeInTheDocument();
  });

  it('has proper styling classes', () => {
    render(<AstroSignIcon sign="virgo" />);
    const icon = screen.getByTitle('Virgo');
    expect(icon).toHaveClass('flex', 'items-center', 'justify-center', 'rounded-full');
  });
});
