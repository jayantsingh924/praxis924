---
title: Zero-shot & few-shot prompting
technology: AI Engineering
framework: Prompt & Context Engineering
level: basic
topic: ''
order: 2
summary: When examples help.
---

# Zero-shot & few-shot prompting

## Main Explanation

Zero-shot and few-shot prompting are techniques used in natural language processing (NLP) and machine learning to improve the performance of language models. **Zero-shot prompting** refers to the ability of a model to perform a task without any prior examples or training data. In other words, the model is expected to generate a response or complete a task based solely on the input prompt, without any additional context or guidance. This approach relies on the model's ability to understand the prompt and generate a response based on its general knowledge and language understanding.

On the other hand, **few-shot prompting** involves providing the model with a limited number of examples or instances of the task, typically between 1-10 examples. This approach is used to fine-tune the model's performance on a specific task, by providing it with a few examples of the desired output. The model can then use these examples to learn the patterns and relationships between the input and output, and generate responses for new, unseen inputs.

The key difference between zero-shot and few-shot prompting is the amount of training data or examples provided to the model. Zero-shot prompting requires the model to have a high level of general knowledge and understanding, as well as the ability to reason and generate responses based on that knowledge. Few-shot prompting, on the other hand, relies on the model's ability to learn from a limited number of examples and adapt to new situations.

Both zero-shot and few-shot prompting have their own advantages and disadvantages. Zero-shot prompting can be useful for tasks where there is limited or no training data available, or where the model needs to generate responses based on its general knowledge. However, it can also be challenging, as the model may not always understand the context or nuances of the prompt. Few-shot prompting, on the other hand, can be more effective for tasks where there is some training data available, but it can also be limited by the quality and quantity of the examples provided.

In terms of applications, zero-shot and few-shot prompting can be used in a variety of NLP tasks, such as text classification, sentiment analysis, and language translation. They can also be used in other areas, such as question answering, text generation, and dialogue systems. The choice between zero-shot and few-shot prompting depends on the specific task, the availability of training data, and the desired level of performance.

Overall, zero-shot and few-shot prompting are powerful techniques for improving the performance of language models, and can be used in a variety of applications. By understanding the strengths and limitations of each approach, developers can design and implement more effective NLP systems that can generate high-quality responses and perform complex tasks with limited training data.

## Practical Example

To demonstrate the effectiveness of zero-shot and few-shot prompting, let's consider a real-world scenario where we want to classify text into different categories. We'll use the Hugging Face Transformers library and the `t5-small` model for this example.

```python
from transformers import T5Tokenizer, T5ForConditionalGeneration

# Initialize the model and tokenizer
model = T5ForConditionalGeneration.from_pretrained('t5-small')
tokenizer = T5Tokenizer.from_pretrained('t5-small')

# Zero-shot prompting example
def zero_shot_prompting(text, categories):
    input_text = f"Classify the text into one of the following categories: {', '.join(categories)}. Text: {text}"
    inputs = tokenizer(input_text, return_tensors='pt')
    outputs = model.generate(**inputs)
    output_text = tokenizer.decode(outputs[0], skip_special_tokens=True)
    return output_text

# Few-shot prompting example
def few_shot_prompting(text, examples, categories):
    input_text = f"Classify the text into one of the following categories: {', '.join(categories)}. The following examples illustrate the categories:\n"
    for example, category in examples:
        input_text += f"Text: {example}, Category: {category}\n"
    input_text += f"Text: {text}"
    inputs = tokenizer(input_text, return_tensors='pt')
    outputs = model.generate(**inputs)
    output_text = tokenizer.decode(outputs[0], skip_special_tokens=True)
    return output_text

# Test the functions
text = "I love playing soccer with my friends."
categories = ['sports', 'music', 'movies']
examples = [("I love watching movies.", 'movies'), ("I love listening to music.", 'music')]

print("Zero-shot prompting:")
print(zero_shot_prompting(text, categories))

print("\nFew-shot prompting:")
print(few_shot_prompting(text, examples, categories))
```

In this example, we define two functions: `zero_shot_prompting` and `few_shot_prompting`. The `zero_shot_prompting` function takes in the text to be classified and the possible categories, while the `few_shot_prompting` function also takes in examples of text and their corresponding categories. We then test these functions with a sample text and categories. The output will be the predicted category for the given text. Note that the quality of the output will depend on the quality of the model and the examples provided.

## Key Principles

* Zero-shot prompting involves providing a model with a task description or prompt without any examples.
* Few-shot prompting involves providing a model with a task description and a few examples to learn from.
* The number of examples provided in few-shot prompting can significantly impact model performance.
* Well-designed prompts can greatly improve model performance, even with limited examples.
* Task descriptions should be clear, concise, and well-defined to facilitate effective prompting.
* Examples used in few-shot prompting should be diverse, relevant, and representative of the task at hand.
* The quality of examples is more important than the quantity in few-shot prompting.
* Prompt engineering techniques, such as priming and chaining, can be used to further improve model performance.

## Summary

This lesson covers zero-shot and few-shot prompting, techniques used in AI models where examples are provided to improve performance. Zero-shot prompting involves providing a model with a task description and no examples, relying on its ability to understand the task and generate a response. Few-shot prompting provides a limited number of examples to help the model learn the task. By the end of this lesson, learners will understand how to apply these techniques to improve the accuracy and effectiveness of AI models, particularly in situations where large datasets are not available.
