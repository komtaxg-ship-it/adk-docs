# Copyright 2025 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Shared sample tool functions used across multiple ADK snippet examples."""

from google.adk.tools import FunctionTool


def get_capital_city(country: str) -> str:
    """Retrieves the capital city of a given country.

    Args:
        country: The name of the country.

    Returns:
        The capital city name, or an error message if not found.
    """
    print(f"--- Tool 'get_capital_city' executing with country: {country} ---")
    country_capitals = {
        "united states": "Washington, D.C.",
        "canada": "Ottawa",
        "france": "Paris",
        "germany": "Berlin",
        "japan": "Tokyo",
    }
    return country_capitals.get(
        country.lower(), f"Capital not found for {country}"
    )


capital_tool = FunctionTool(func=get_capital_city)
