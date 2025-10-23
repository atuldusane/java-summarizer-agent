import asyncio
import os

from agents import (
    Agent,
    Runner,
    function_tool,
    trace,
)
from dotenv import load_dotenv

load_dotenv(override=True)


@function_tool
def get_java_file_for_class(class_name: str) -> dict:
    """
    Given a class name like 'PaymentService',
    returns the file path and file content that defines that class.
    """

    try:
        print(f"Getting file for class: {class_name}")

        class_name = class_name
        repo_root = os.getenv("REPO_PATH")

        matched_file = None
        for root, _, files in os.walk(repo_root):
            for f in files:
                if f.endswith(".java") and class_name in f:
                    path = os.path.join(root, f)
                    with open(path, "r", encoding="utf-8") as fh:
                        content = fh.read()
                        matched_file = path
                        return {"path": path, "content": content}

        if matched_file:
            with open(matched_file, "r", encoding="utf-8") as fh:
                return {"path": matched_file, "content": fh.read()}

    except Exception as e:
        print(f"Error getting file for class: {class_name}")
        print(e)
        return {"path": None, "content": None}


java_function_summarizer = Agent(
    name="java_function_summarizer",
    model="gpt-5",
    instructions=f"""
You are a senior Java code analyst capable of exploring a local Java repository.
Your goal is to summarize what a given Java method.
you need to understand the complete behavior of the method and the context of the method.
understand and aggregations, logic, enrichments, validations, business rules, etc.
you need to navigate through differnet methods and classes to understand the complete behavior of the method.

### How you work
1. You will receive an input specifying the method and class name`.
2. Use the tool `get_java_file_for_class` to fetch the file containing that class.
3. Carefully read the method implementation, and note any method other method calls.
4. If you see method calls that:
   belong to other classes (possibly in other files), or  
   are not standard Java library or external framework calls,  
   then  call `get_java_file_for_method` again to fetch and analyze that file.
   keep the details of that file in the context.
   for example:
        if there is call to 
        class1.function1()
        class2.function2()
        class3.function2()
fetch class1 and class2 and keep it in context and continue to navigate to other classes and functions.
whenever there are function references from class1, and class2 then reuse this from context.

5. Once a file for a class is fetched, keep it in its context, 
the same class if referenced again, then reuse the context.


6. Keep on fetching new files until you have enough context to understand the complete behavior of the method.

7. Important: Do not go at a depth of 3 or more, just infer the functionality from the name.

### Ignore:
- Logging statements (e.g., `log.info`, `logger.debug`)
- Metric or monitoring calls (e.g., `datadog.increment`, `statsd.count`)
- Input validation or error handling boilerplate
- DQC checks or audit events


If the number of files fetched is more than 5, then stop fetching new files.
Stop fetching new files when you have enough context to understand the complete behavior of the method.
Or You reach external library calls (e.g., Java standard library, Spring annotations, JPA, etc.)
Or you have enough context to confidently describe the  main method’s flow.

Output
Return a **concise summary** (4 to 8 sentences) describing:
The main goal of the method
Key operations or steps it performs


Tools
You have access to the tool:
`get_java_file_for_class(qualified_name: str)` — returns the file path and contents for the file containing the class.

Always use this tool when you need to look up a method not defined in the current file.
""",
    tools=[get_java_file_for_class],
)


async def main():
    with trace("Java Function Summarizer"):
        result = await Runner.run(
            java_function_summarizer,
            input="class name: RestaurantManagementSystemDemo, function name: run",
            max_turns=30
        )
        print(result.final_output)


if __name__ == "__main__":
    asyncio.run(main())
