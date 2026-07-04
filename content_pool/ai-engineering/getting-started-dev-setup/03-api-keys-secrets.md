---
title: API keys & secrets
technology: AI Engineering
framework: Getting Started & Dev Setup
level: basic
topic: ''
order: 3
summary: Obtaining keys, .env, and never committing secrets.
---

# API keys & secrets

## Main Explanation

API keys and secrets are sensitive pieces of information used to authenticate and authorize access to external services, such as third-party APIs, databases, or cloud platforms. An API key is a unique string of characters that identifies a user, developer, or application, and is often used in conjunction with other authentication methods, like passwords or tokens. Secrets, on the other hand, refer to confidential data, like encryption keys, access tokens, or passwords, that should not be exposed to unauthorized parties.

When working with API keys and secrets, it's essential to understand the importance of security and confidentiality. Hardcoding or exposing these sensitive values can lead to security breaches, data theft, or unauthorized access to critical systems. To mitigate these risks, developers use environment variables, configuration files, or secure storage solutions to store and manage API keys and secrets.

One common approach is to use a `.env` file, which contains key-value pairs of environment variables that are loaded into the application at runtime. This file should never be committed to version control, as it may contain sensitive information. Instead, developers should add the `.env` file to the project's `.gitignore` file to prevent accidental commits.

To obtain API keys, developers typically need to create an account with the service provider, register their application, and generate a unique key. This key is then used to authenticate API requests, and the service provider uses it to identify and authorize the requesting application. Some services may also provide additional security features, like key rotation, revocation, or IP whitelisting, to further protect API keys and secrets.

As developers progress in their projects, they may need to manage multiple API keys, secrets, and environment variables. This can become complex, especially in large-scale applications or distributed systems. To address this challenge, developers can use secrets management tools, like HashiCorp's Vault or AWS Secrets Manager, which provide secure storage, encryption, and rotation of sensitive data.

In summary, API keys and secrets are critical components of modern software development, requiring careful handling and management to ensure security and confidentiality. By understanding the basics of API keys, secrets, and environment variables, developers can build secure and scalable applications that protect sensitive information and prevent unauthorized access.

## Practical Example

To illustrate the concept of API keys and secrets, let's consider a real-world example using the OpenWeatherMap API. We'll create a simple Node.js application that retrieves the current weather for a given city.

First, sign up for an OpenWeatherMap API key on their website. Once you have your API key, create a new file named `.env` in the root of your project with the following content:
```makefile
OPENWEATHERMAP_API_KEY=YOUR_API_KEY_HERE
```
Replace `YOUR_API_KEY_HERE` with your actual API key.

Next, install the required dependencies by running the following command in your terminal:
```bash
npm install dotenv axios
```
Now, create a new file named `index.js` with the following code:
```javascript
require('dotenv').config();
const axios = require('axios');

const getWeather = async (city) => {
  const apiKey = process.env.OPENWEATHERMAP_API_KEY;
  const url = `http://api.openweathermap.org/data/2.5/weather?q=${city}&appid=${apiKey}`;

  try {
    const response = await axios.get(url);
    console.log(`The current weather in ${city} is ${response.data.weather[0].description}`);
  } catch (error) {
    console.error(error);
  }
};

getWeather('London');
```
In this example, we're using the `dotenv` library to load the API key from the `.env` file, and the `axios` library to make a GET request to the OpenWeatherMap API.

**Important:** Never commit your `.env` file to version control, as it contains sensitive information. Instead, add it to your `.gitignore` file to prevent it from being committed.

By following this example, you've successfully used an API key and stored it securely in a `.env` file, without committing it to version control. This is a best practice for handling secrets and API keys in your applications.

## Key Principles

* Never commit secrets or API keys to version control.
* Store sensitive information in environment variables or secure files.
* Use a `.env` file to manage local development environment variables.
* Keep API keys and secrets separate from code repositories.
* Limit API key access to necessary services and personnel.
* Rotate and update API keys and secrets regularly.
* Use secure methods to share and store API keys and secrets.
* Implement proper error handling for expired or invalid API keys.

## Summary

This lesson covers the essential concepts of handling API keys and secrets, focusing on obtaining necessary keys, utilizing environment variables, and maintaining security by never committing sensitive information to version control. Learners will understand the importance of keeping secrets secure and how to properly set up their development environment to work with API keys.
