/** @type {import('tailwindcss').Config} */
export default {
    content: [
        "./index.html",
        "./src/**/*.{js,ts,jsx,tsx}",
    ],
    theme: {
        extend: {
            colors: {
                cyber: {
                    cyan: '#00f3ff',
                    purple: '#8e44ad',
                    dark: '#0d0d0d',
                    gray: '#1a1a1a',
                }
            },
            boxShadow: {
                'neon': '0 0 20px rgba(0, 243, 255, 0.5)',
                'neon-hover': '0 0 30px rgba(0, 243, 255, 0.8)',
            }
        },
    },
    plugins: [],
}
