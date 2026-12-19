import { definePreset } from '@primeuix/themes'
import Aura from '@primeuix/themes/aura'

/** PrimeVue's Aura theme recoloured with Twitch's purple. */
export const TwitchTheme = definePreset(Aura, {
  semantic: {
    primary: {
      50: '#f5f0ff',
      100: '#e9ddff',
      200: '#d4bbff',
      300: '#bf94ff',
      400: '#a970ff',
      500: '#9146ff',
      600: '#772ce8',
      700: '#5c16c5',
      800: '#451093',
      900: '#2f0a63',
      950: '#1c0640',
    },
  },
})
