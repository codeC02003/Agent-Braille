// Theme Toggle
const themeToggle = document.getElementById('themeToggle');
const htmlElement = document.documentElement;

// Load theme from localStorage
if (localStorage.getItem('theme') === 'dark') {
    document.body.classList.add('dark-mode');
    themeToggle.textContent = '☀️';
}

themeToggle.addEventListener('click', () => {
    document.body.classList.toggle('dark-mode');
    const isDarkMode = document.body.classList.contains('dark-mode');
    themeToggle.textContent = isDarkMode ? '☀️' : '🌙';
    localStorage.setItem('theme', isDarkMode ? 'dark' : 'light');
});

// Copy to Clipboard Function
function copyToClipboard(elementId) {
    const element = document.getElementById(elementId);
    const text = element.textContent;
    
    if (text === '-') {
        alert('Nothing to copy yet. Please enter a value to convert.');
        return;
    }
    
    navigator.clipboard.writeText(text).then(() => {
        const button = event.target;
        const originalText = button.textContent;
        button.textContent = '✅ Copied!';
        button.classList.add('copied');
        
        setTimeout(() => {
            button.textContent = originalText;
            button.classList.remove('copied');
        }, 2000);
    }).catch(() => {
        alert('Failed to copy');
    });
}

// Temperature Conversion
function convertTemperature() {
    const value = parseFloat(document.getElementById('tempFrom').value);
    const fromUnit = document.getElementById('tempFromUnit').value;
    const toUnit = document.getElementById('tempToUnit').value;
    
    if (isNaN(value) || value === '') {
        document.getElementById('tempResult').textContent = '-';
        return;
    }
    
    let celsius;
    
    // Convert to Celsius first
    if (fromUnit === 'celsius') celsius = value;
    else if (fromUnit === 'fahrenheit') celsius = (value - 32) * 5/9;
    else if (fromUnit === 'kelvin') celsius = value - 273.15;
    
    // Convert from Celsius to target
    let result;
    if (toUnit === 'celsius') result = celsius;
    else if (toUnit === 'fahrenheit') result = (celsius * 9/5) + 32;
    else if (toUnit === 'kelvin') result = celsius + 273.15;
    
    document.getElementById('tempResult').textContent = result.toFixed(2) + '°';
}

// Length Conversion
function convertLength() {
    const value = parseFloat(document.getElementById('lengthFrom').value);
    const fromUnit = document.getElementById('lengthFromUnit').value;
    const toUnit = document.getElementById('lengthToUnit').value;
    
    if (isNaN(value) || value === '') {
        document.getElementById('lengthResult').textContent = '-';
        return;
    }
    
    const toMeters = {
        'meter': 1,
        'kilometer': 1000,
        'centimeter': 0.01,
        'mile': 1609.34,
        'yard': 0.9144,
        'foot': 0.3048,
        'inch': 0.0254
    };
    
    const meters = value * toMeters[fromUnit];
    const result = meters / toMeters[toUnit];
    
    document.getElementById('lengthResult').textContent = result.toFixed(4);
}

// Weight Conversion
function convertWeight() {
    const value = parseFloat(document.getElementById('weightFrom').value);
    const fromUnit = document.getElementById('weightFromUnit').value;
    const toUnit = document.getElementById('weightToUnit').value;
    
    if (isNaN(value) || value === '') {
        document.getElementById('weightResult').textContent = '-';
        return;
    }
    
    const toGrams = {
        'kilogram': 1000,
        'gram': 1,
        'milligram': 0.001,
        'pound': 453.592,
        'ounce': 28.3495,
        'ton': 1000000
    };
    
    const grams = value * toGrams[fromUnit];
    const result = grams / toGrams[toUnit];
    
    document.getElementById('weightResult').textContent = result.toFixed(4);
}

// Volume Conversion
function convertVolume() {
    const value = parseFloat(document.getElementById('volumeFrom').value);
    const fromUnit = document.getElementById('volumeFromUnit').value;
    const toUnit = document.getElementById('volumeToUnit').value;
    
    if (isNaN(value) || value === '') {
        document.getElementById('volumeResult').textContent = '-';
        return;
    }
    
    const toMilliliters = {
        'liter': 1000,
        'milliliter': 1,
        'gallon': 3785.41,
        'quart': 946.353,
        'pint': 473.176,
        'cup': 236.588
    };
    
    const milliliters = value * toMilliliters[fromUnit];
    const result = milliliters / toMilliliters[toUnit];
    
    document.getElementById('volumeResult').textContent = result.toFixed(4);
}

// Area Conversion
function convertArea() {
    const value = parseFloat(document.getElementById('areaFrom').value);
    const fromUnit = document.getElementById('areaFromUnit').value;
    const toUnit = document.getElementById('areaToUnit').value;
    
    if (isNaN(value) || value === '') {
        document.getElementById('areaResult').textContent = '-';
        return;
    }
    
    const toSquareMeters = {
        'square-meter': 1,
        'square-kilometer': 1000000,
        'square-centimeter': 0.0001,
        'square-mile': 2589988.110336,
        'hectare': 10000,
        'acre': 4046.856
    };
    
    const squareMeters = value * toSquareMeters[fromUnit];
    const result = squareMeters / toSquareMeters[toUnit];
    
    document.getElementById('areaResult').textContent = result.toFixed(4);
}

// Speed Conversion
function convertSpeed() {
    const value = parseFloat(document.getElementById('speedFrom').value);
    const fromUnit = document.getElementById('speedFromUnit').value;
    const toUnit = document.getElementById('speedToUnit').value;
    
    if (isNaN(value) || value === '') {
        document.getElementById('speedResult').textContent = '-';
        return;
    }
    
    // Convert to m/s first
    const toMPS = {
        'mps': 1,
        'kph': 0.27778,
        'mph': 0.44704,
        'knot': 0.51444
    };
    
    // Convert to target
    const fromMPS = {
        'mps': 1,
        'kph': 3.6,
        'mph': 2.23694,
        'knot': 1.94384
    };
    
    const mps = value * toMPS[fromUnit];
    const result = mps * fromMPS[toUnit];
    
    document.getElementById('speedResult').textContent = result.toFixed(4);
}