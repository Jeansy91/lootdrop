// Shared Tailwind (Play CDN) config. Semantic colours point at the CSS custom
// properties defined per theme in theme.css (space separated RGB channels).
const v = (name) => `rgb(var(--${name}) / <alpha-value>)`;
tailwind.config = {
  theme: {
    borderRadius: { none: '0', sm: '0', DEFAULT: '0', md: '0', lg: '0', xl: '0', '2xl': '0', '3xl': '0', full: '9999px' },
    borderWidth: { DEFAULT: '2px', 0: '0', 2: '2px', 4: '4px' },
    boxShadow: {
      DEFAULT: '4px 4px 0 0 rgb(var(--shadow))',
      lg: '6px 6px 0 0 rgb(var(--shadow))',
      '2xl': '8px 8px 0 0 rgb(var(--shadow))',
      none: 'none',
    },
    extend: {
      colors: {
        bg: v('bg'), panel: v('panel'), inset: v('inset'), line: v('line'), hover: v('hover'),
        ink: v('ink'), mute: v('mute'), accent: v('accent'), onaccent: v('onaccent'),
        danger: v('danger'), warn: v('warn'),
        legendary: v('legendary'), rare: v('rare'), common: v('common'),
      },
      fontFamily: {
        sans: ['"Loot Digits"', '"Pixelify Sans"', 'ui-monospace', 'system-ui', 'sans-serif'],
        pixel: ['"Press Start 2P"', 'ui-monospace', 'monospace'],
      },
    },
  },
};
