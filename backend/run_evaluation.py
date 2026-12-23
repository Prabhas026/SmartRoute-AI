
import asyncio
import json
import time
import httpx


API_URL = "http://127.0.0.1:8001/chat"


async def run_evaluation():

    # Load benchmark dataset
    with open("evaluation_dataset.json", "r", encoding="utf-8") as file:
        dataset = json.load(file)

    results = []

    async with httpx.AsyncClient(timeout=120.0) as client:

        for item in dataset:

            print("\n" + "=" * 60)
            print("Test ID:", item["id"])
            print("Category:", item["category"])
            print("Prompt:", item["prompt"])

            start_time = time.time()

            try:
                response = await client.post(
                    API_URL,
                    json={"prompt": item["prompt"]}
                )

                response.raise_for_status()

                data = response.json()

                latency = round(time.time() - start_time, 3)

                evaluation = data["evaluation"]

                result = {
                    "id": item["id"],
                    "category": item["category"],
                    "model": data["selected_model"],
                    "latency": latency,
                    "relevance": evaluation["relevance_score"],
                    "completeness": evaluation["completeness_score"],
                    "quality": evaluation["quality_score"],
                    "evaluation_method": evaluation["evaluation_method"],
                    "status": "success"
                }

                results.append(result)

                print("Model:", result["model"])
                print("Latency:", latency, "seconds")
                print("Relevance:", result["relevance"])
                print("Completeness:", result["completeness"])
                print("Quality:", result["quality"])
                print("Evaluation Method:", result["evaluation_method"])

            except Exception as error:

                print("Test failed:", str(error))

                results.append({
                    "id": item["id"],
                    "category": item["category"],
                    "status": "failed",
                    "error": str(error)
                })

    # Calculate aggregate statistics
    successful = [
        item for item in results
        if item["status"] == "success"
    ]

    total = len(results)

    if successful:

        average_quality = round(
            sum(item["quality"] for item in successful)
            / len(successful), 2
        )

        average_latency = round(
            sum(item["latency"] for item in successful)
            / len(successful), 3
        )

        average_relevance = round(
            sum(item["relevance"] for item in successful)
            / len(successful), 2
        )

        average_completeness = round(
            sum(item["completeness"] for item in successful)
            / len(successful), 2
        )

    else:
        average_quality = 0
        average_latency = 0
        average_relevance = 0
        average_completeness = 0

    report = {
        "total_tests": total,
        "successful_tests": len(successful),
        "failed_tests": total - len(successful),
        "average_quality": average_quality,
        "average_relevance": average_relevance,
        "average_completeness": average_completeness,
        "average_latency_seconds": average_latency,
        "results": results
    }

    # Save benchmark report
    with open("evaluation_report.json", "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\n" + "=" * 60)
    print("SMARTROUTE AI - EVALUATION REPORT")
    print("=" * 60)
    print("Total Tests:", total)
    print("Successful:", len(successful))
    print("Failed:", total - len(successful))
    print("Average Quality:", average_quality)
    print("Average Relevance:", average_relevance)
    print("Average Completeness:", average_completeness)
    print("Average Latency:", average_latency, "seconds")
    print("\nReport saved to evaluation_report.json")


if __name__ == "__main__":
    asyncio.run(run_evaluation())
