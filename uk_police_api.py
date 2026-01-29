"""
UK Police API Client

A Python client for interacting with the UK Police Data API (https://data.police.uk/api/).
This API provides access to crime data, police force information, neighbourhood details,
stop and search records, and more for England, Wales, and Northern Ireland.

No authentication required. Rate limit: 15 requests/second (burst up to 30).
"""

from typing import Optional, Union
from dataclasses import dataclass
import requests


@dataclass
class Coordinate:
    """Represents a latitude/longitude coordinate pair."""
    latitude: float
    longitude: float


class UKPoliceAPIError(Exception):
    """Exception raised for UK Police API errors."""

    def __init__(self, message: str, status_code: Optional[int] = None):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class UKPoliceAPI:
    """
    Client for the UK Police Data API.

    Provides methods to access:
    - Police forces and senior officers
    - Neighbourhoods and their boundaries, events, priorities, and team members
    - Street-level crime data and outcomes
    - Stop and search records
    - Crime categories and data availability dates

    Example:
        >>> api = UKPoliceAPI()
        >>> forces = api.get_forces()
        >>> crimes = api.get_street_level_crimes(lat=51.5074, lng=-0.1278, date="2024-01")
    """

    BASE_URL = "https://data.police.uk/api"

    def __init__(self, timeout: int = 30):
        """
        Initialize the UK Police API client.

        Args:
            timeout: Request timeout in seconds (default: 30)
        """
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/json",
            "User-Agent": "UKPoliceAPI-Python-Client/1.0"
        })

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[dict] = None,
        data: Optional[dict] = None
    ) -> Union[dict, list]:
        """
        Make an HTTP request to the API.

        Args:
            method: HTTP method (GET or POST)
            endpoint: API endpoint path
            params: Query parameters
            data: Form data for POST requests

        Returns:
            Parsed JSON response

        Raises:
            UKPoliceAPIError: If the request fails
        """
        url = f"{self.BASE_URL}{endpoint}"

        # Filter out None values from params
        if params:
            params = {k: v for k, v in params.items() if v is not None}

        try:
            response = self.session.request(
                method=method,
                url=url,
                params=params,
                data=data,
                timeout=self.timeout
            )

            if response.status_code == 404:
                return None

            if response.status_code == 400:
                raise UKPoliceAPIError(
                    "Bad request - check parameters or use POST for large polygon queries",
                    status_code=400
                )

            if response.status_code == 503:
                raise UKPoliceAPIError(
                    "Service unavailable - query may contain too many results (>10,000)",
                    status_code=503
                )

            response.raise_for_status()

            if not response.content:
                return None

            return response.json()

        except requests.exceptions.Timeout:
            raise UKPoliceAPIError("Request timed out")
        except requests.exceptions.RequestException as e:
            raise UKPoliceAPIError(f"Request failed: {str(e)}")

    def _get(self, endpoint: str, params: Optional[dict] = None) -> Union[dict, list]:
        """Make a GET request."""
        return self._request("GET", endpoint, params=params)

    def _post(self, endpoint: str, data: Optional[dict] = None) -> Union[dict, list]:
        """Make a POST request."""
        return self._request("POST", endpoint, data=data)

    # =========================================================================
    # Forces Endpoints
    # =========================================================================

    def get_forces(self) -> list[dict]:
        """
        Get a list of all police forces.

        Returns:
            List of force objects with 'id' and 'name' fields

        Example:
            >>> api.get_forces()
            [{'id': 'avon-and-somerset', 'name': 'Avon and Somerset Constabulary'}, ...]
        """
        return self._get("/forces")

    def get_force(self, force_id: str) -> Optional[dict]:
        """
        Get detailed information about a specific police force.

        Args:
            force_id: The force identifier (e.g., 'metropolitan', 'west-yorkshire')

        Returns:
            Force details including description, URL, engagement methods, and telephone

        Example:
            >>> api.get_force('metropolitan')
            {'id': 'metropolitan', 'name': 'Metropolitan Police Service', ...}
        """
        return self._get(f"/forces/{force_id}")

    def get_force_senior_officers(self, force_id: str) -> list[dict]:
        """
        Get senior officers for a specific police force.

        Args:
            force_id: The force identifier

        Returns:
            List of senior officers with name, rank, and bio

        Example:
            >>> api.get_force_senior_officers('metropolitan')
            [{'name': 'Sir Mark Rowley', 'rank': 'Commissioner', ...}, ...]
        """
        return self._get(f"/forces/{force_id}/people") or []

    # =========================================================================
    # Neighbourhood Endpoints
    # =========================================================================

    def get_neighbourhoods(self, force_id: str) -> list[dict]:
        """
        Get all neighbourhoods for a police force.

        Args:
            force_id: The force identifier

        Returns:
            List of neighbourhood objects with 'id' and 'name' fields

        Example:
            >>> api.get_neighbourhoods('leicestershire')
            [{'id': 'NC04', 'name': 'City Centre'}, ...]
        """
        return self._get(f"/{force_id}/neighbourhoods") or []

    def get_neighbourhood(self, force_id: str, neighbourhood_id: str) -> Optional[dict]:
        """
        Get detailed information about a specific neighbourhood.

        Args:
            force_id: The force identifier
            neighbourhood_id: The neighbourhood identifier

        Returns:
            Neighbourhood details including name, description, links, and contact details

        Example:
            >>> api.get_neighbourhood('leicestershire', 'NC04')
            {'name': 'City Centre', 'url_force': '...', 'contact_details': {...}, ...}
        """
        return self._get(f"/{force_id}/{neighbourhood_id}")

    def get_neighbourhood_boundary(
        self,
        force_id: str,
        neighbourhood_id: str
    ) -> list[dict]:
        """
        Get the boundary coordinates for a neighbourhood.

        Args:
            force_id: The force identifier
            neighbourhood_id: The neighbourhood identifier

        Returns:
            List of latitude/longitude coordinate pairs defining the boundary

        Example:
            >>> api.get_neighbourhood_boundary('leicestershire', 'NC04')
            [{'latitude': '52.6394052587', 'longitude': '-1.1458618876'}, ...]
        """
        return self._get(f"/{force_id}/{neighbourhood_id}/boundary") or []

    def get_neighbourhood_events(
        self,
        force_id: str,
        neighbourhood_id: str
    ) -> list[dict]:
        """
        Get upcoming events for a neighbourhood.

        Args:
            force_id: The force identifier
            neighbourhood_id: The neighbourhood identifier

        Returns:
            List of events with title, description, address, and date/time

        Example:
            >>> api.get_neighbourhood_events('leicestershire', 'NC04')
            [{'title': 'Community Meeting', 'address': '...', 'start_date': '...', ...}, ...]
        """
        return self._get(f"/{force_id}/{neighbourhood_id}/events") or []

    def get_neighbourhood_priorities(
        self,
        force_id: str,
        neighbourhood_id: str
    ) -> list[dict]:
        """
        Get policing priorities for a neighbourhood.

        Args:
            force_id: The force identifier
            neighbourhood_id: The neighbourhood identifier

        Returns:
            List of priorities with issue, action, and dates

        Example:
            >>> api.get_neighbourhood_priorities('leicestershire', 'NC04')
            [{'issue': 'Anti-social behaviour', 'action': '...', ...}, ...]
        """
        return self._get(f"/{force_id}/{neighbourhood_id}/priorities") or []

    def get_neighbourhood_team(
        self,
        force_id: str,
        neighbourhood_id: str
    ) -> list[dict]:
        """
        Get the neighbourhood policing team members.

        Args:
            force_id: The force identifier
            neighbourhood_id: The neighbourhood identifier

        Returns:
            List of team members with name, rank, and bio

        Example:
            >>> api.get_neighbourhood_team('leicestershire', 'NC04')
            [{'name': 'John Smith', 'rank': 'Sergeant', 'bio': '...', ...}, ...]
        """
        return self._get(f"/{force_id}/{neighbourhood_id}/people") or []

    def locate_neighbourhood(self, lat: float, lng: float) -> Optional[dict]:
        """
        Find which neighbourhood a coordinate falls within.

        Args:
            lat: Latitude
            lng: Longitude

        Returns:
            Dictionary with 'force' and 'neighbourhood' identifiers, or None

        Example:
            >>> api.locate_neighbourhood(51.5074, -0.1278)
            {'force': 'metropolitan', 'neighbourhood': 'E05000026'}
        """
        return self._get("/locate-neighbourhood", params={"q": f"{lat},{lng}"})

    # =========================================================================
    # Crime Endpoints
    # =========================================================================

    def get_crime_categories(self, date: Optional[str] = None) -> list[dict]:
        """
        Get available crime categories.

        Args:
            date: Optional date in YYYY-MM format. Defaults to latest available.

        Returns:
            List of crime categories with 'url' and 'name' fields

        Example:
            >>> api.get_crime_categories()
            [{'url': 'all-crime', 'name': 'All crime'},
             {'url': 'burglary', 'name': 'Burglary'}, ...]
        """
        return self._get("/crime-categories", params={"date": date}) or []

    def get_crime_dates(self) -> list[str]:
        """
        Get available dates for crime data.

        Returns:
            List of available dates in YYYY-MM format, most recent first

        Example:
            >>> api.get_crime_dates()
            ['2024-01', '2023-12', '2023-11', ...]
        """
        result = self._get("/crimes-street-dates")
        if result:
            return [item["date"] for item in result]
        return []

    def get_crime_last_updated(self) -> Optional[str]:
        """
        Get the date when crime data was last updated.

        Returns:
            Date string in ISO format

        Example:
            >>> api.get_crime_last_updated()
            '2024-02-01'
        """
        result = self._get("/crime-last-updated")
        return result.get("date") if result else None

    def get_street_level_crimes(
        self,
        lat: Optional[float] = None,
        lng: Optional[float] = None,
        poly: Optional[list[Coordinate]] = None,
        date: Optional[str] = None,
        category: str = "all-crime"
    ) -> list[dict]:
        """
        Get street-level crimes at a location or within a polygon.

        Args:
            lat: Latitude (required if poly not provided)
            lng: Longitude (required if poly not provided)
            poly: List of Coordinate objects defining a polygon boundary
            date: Date in YYYY-MM format (defaults to latest)
            category: Crime category (default: 'all-crime')

        Returns:
            List of crime objects with category, location, outcome status, and more

        Notes:
            - Locations are approximate (anonymized to protect victims)
            - Max 10,000 crimes per query
            - Use POST for large polygons (GET has 4094 char limit)

        Example:
            >>> api.get_street_level_crimes(lat=52.629729, lng=-1.131592, date="2024-01")
            [{'category': 'violent-crime', 'location': {...}, ...}, ...]

            >>> # Using polygon
            >>> poly = [Coordinate(52.268, -0.543), Coordinate(52.794, -0.238), ...]
            >>> api.get_street_level_crimes(poly=poly, date="2024-01")
        """
        if poly:
            # Use POST for polygon queries
            poly_str = ":".join([f"{c.latitude},{c.longitude}" for c in poly])
            return self._post(
                f"/crimes-street/{category}",
                data={"poly": poly_str, "date": date}
            ) or []
        else:
            return self._get(
                f"/crimes-street/{category}",
                params={"lat": lat, "lng": lng, "date": date}
            ) or []

    def get_crimes_at_location(
        self,
        location_id: Optional[int] = None,
        lat: Optional[float] = None,
        lng: Optional[float] = None,
        date: Optional[str] = None
    ) -> list[dict]:
        """
        Get crimes at a specific location.

        Args:
            location_id: A location ID from a previous crime response
            lat: Latitude (alternative to location_id)
            lng: Longitude (alternative to location_id)
            date: Date in YYYY-MM format

        Returns:
            List of crime objects at the specified location

        Example:
            >>> api.get_crimes_at_location(location_id=884227, date="2024-01")
            >>> # or
            >>> api.get_crimes_at_location(lat=52.629729, lng=-1.131592, date="2024-01")
        """
        params = {"date": date}
        if location_id is not None:
            params["location_id"] = location_id
        else:
            params["lat"] = lat
            params["lng"] = lng
        return self._get("/crimes-at-location", params=params) or []

    def get_crimes_no_location(
        self,
        category: str,
        force_id: str,
        date: Optional[str] = None
    ) -> list[dict]:
        """
        Get crimes that could not be mapped to a location.

        Args:
            category: Crime category (e.g., 'all-crime', 'burglary')
            force_id: The force identifier
            date: Date in YYYY-MM format

        Returns:
            List of crime objects without specific locations

        Example:
            >>> api.get_crimes_no_location('all-crime', 'leicestershire', '2024-01')
        """
        return self._get(
            "/crimes-no-location",
            params={"category": category, "force": force_id, "date": date}
        ) or []

    # =========================================================================
    # Outcomes Endpoints
    # =========================================================================

    def get_outcomes_for_crime(self, crime_id: str) -> Optional[dict]:
        """
        Get outcomes for a specific crime.

        Args:
            crime_id: The 64-character crime persistent ID

        Returns:
            Crime object with outcomes list, or None if not found

        Example:
            >>> api.get_outcomes_for_crime('abc123...')  # 64-char ID
            {'crime': {...}, 'outcomes': [{'category': {...}, 'date': '...'}, ...]}
        """
        return self._get(f"/outcomes-for-crime/{crime_id}")

    def get_outcomes_at_location(
        self,
        location_id: Optional[int] = None,
        lat: Optional[float] = None,
        lng: Optional[float] = None,
        poly: Optional[list[Coordinate]] = None,
        date: Optional[str] = None
    ) -> list[dict]:
        """
        Get crime outcomes at a specific location or within a polygon.

        Args:
            location_id: A location ID from a previous response
            lat: Latitude
            lng: Longitude
            poly: List of Coordinate objects defining a polygon
            date: Date in YYYY-MM format

        Returns:
            List of outcome objects

        Notes:
            Max 10,000 outcomes per query.

        Example:
            >>> api.get_outcomes_at_location(lat=52.629729, lng=-1.131592, date="2024-01")
        """
        if poly:
            poly_str = ":".join([f"{c.latitude},{c.longitude}" for c in poly])
            return self._post(
                "/outcomes-at-location",
                data={"poly": poly_str, "date": date}
            ) or []
        else:
            params = {"date": date}
            if location_id is not None:
                params["location_id"] = location_id
            else:
                params["lat"] = lat
                params["lng"] = lng
            return self._get("/outcomes-at-location", params=params) or []

    # =========================================================================
    # Stop and Search Endpoints
    # =========================================================================

    def get_stop_and_searches_by_area(
        self,
        lat: Optional[float] = None,
        lng: Optional[float] = None,
        poly: Optional[list[Coordinate]] = None,
        date: Optional[str] = None
    ) -> list[dict]:
        """
        Get stop and searches at a location or within a polygon.

        Args:
            lat: Latitude
            lng: Longitude
            poly: List of Coordinate objects defining a polygon
            date: Date in YYYY-MM format

        Returns:
            List of stop and search records

        Notes:
            Locations are approximate (anonymized).

        Example:
            >>> api.get_stop_and_searches_by_area(lat=52.629729, lng=-1.131592, date="2024-01")
            [{'type': 'Person search', 'outcome': '...', 'gender': 'Male', ...}, ...]
        """
        if poly:
            poly_str = ":".join([f"{c.latitude},{c.longitude}" for c in poly])
            return self._post(
                "/stops-street",
                data={"poly": poly_str, "date": date}
            ) or []
        else:
            return self._get(
                "/stops-street",
                params={"lat": lat, "lng": lng, "date": date}
            ) or []

    def get_stop_and_searches_at_location(
        self,
        location_id: int,
        date: Optional[str] = None
    ) -> list[dict]:
        """
        Get stop and searches at a specific location.

        Args:
            location_id: A location ID from a previous response
            date: Date in YYYY-MM format

        Returns:
            List of stop and search records at the location

        Example:
            >>> api.get_stop_and_searches_at_location(884227, date="2024-01")
        """
        return self._get(
            "/stops-at-location",
            params={"location_id": location_id, "date": date}
        ) or []

    def get_stop_and_searches_no_location(
        self,
        force_id: str,
        date: Optional[str] = None
    ) -> list[dict]:
        """
        Get stop and searches that could not be mapped to a location.

        Args:
            force_id: The force identifier
            date: Date in YYYY-MM format

        Returns:
            List of stop and search records without specific locations

        Example:
            >>> api.get_stop_and_searches_no_location('leicestershire', '2024-01')
        """
        return self._get(
            "/stops-no-location",
            params={"force": force_id, "date": date}
        ) or []

    def get_stop_and_searches_by_force(
        self,
        force_id: str,
        date: Optional[str] = None
    ) -> list[dict]:
        """
        Get all stop and searches for a police force.

        Args:
            force_id: The force identifier
            date: Date in YYYY-MM format

        Returns:
            List of all stop and search records for the force

        Example:
            >>> api.get_stop_and_searches_by_force('metropolitan', '2024-01')
        """
        return self._get(
            "/stops-force",
            params={"force": force_id, "date": date}
        ) or []

    # =========================================================================
    # Convenience Methods
    # =========================================================================

    def search_crimes(
        self,
        lat: float,
        lng: float,
        radius_months: int = 1,
        categories: Optional[list[str]] = None
    ) -> dict[str, list[dict]]:
        """
        Search for crimes at a location across multiple months and categories.

        Args:
            lat: Latitude
            lng: Longitude
            radius_months: Number of recent months to search (default: 1)
            categories: List of crime categories to filter (default: all)

        Returns:
            Dictionary mapping dates to lists of crimes

        Example:
            >>> results = api.search_crimes(52.629729, -1.131592, radius_months=3)
            >>> for date, crimes in results.items():
            ...     print(f"{date}: {len(crimes)} crimes")
        """
        available_dates = self.get_crime_dates()[:radius_months]
        results = {}

        for date in available_dates:
            if categories:
                crimes = []
                for cat in categories:
                    crimes.extend(
                        self.get_street_level_crimes(lat=lat, lng=lng, date=date, category=cat)
                    )
            else:
                crimes = self.get_street_level_crimes(lat=lat, lng=lng, date=date)
            results[date] = crimes

        return results

    def get_force_details(self, force_id: str) -> dict:
        """
        Get comprehensive details about a police force.

        Combines force information with senior officers.

        Args:
            force_id: The force identifier

        Returns:
            Dictionary with force details and senior officers

        Example:
            >>> details = api.get_force_details('metropolitan')
            >>> print(details['name'])
            >>> print(f"Officers: {len(details['senior_officers'])}")
        """
        force = self.get_force(force_id) or {}
        force["senior_officers"] = self.get_force_senior_officers(force_id)
        return force

    def get_neighbourhood_details(self, force_id: str, neighbourhood_id: str) -> dict:
        """
        Get comprehensive details about a neighbourhood.

        Combines neighbourhood info with boundary, team, events, and priorities.

        Args:
            force_id: The force identifier
            neighbourhood_id: The neighbourhood identifier

        Returns:
            Dictionary with all neighbourhood information

        Example:
            >>> details = api.get_neighbourhood_details('leicestershire', 'NC04')
            >>> print(details['name'])
            >>> print(f"Team size: {len(details['team'])}")
        """
        neighbourhood = self.get_neighbourhood(force_id, neighbourhood_id) or {}
        neighbourhood["boundary"] = self.get_neighbourhood_boundary(force_id, neighbourhood_id)
        neighbourhood["team"] = self.get_neighbourhood_team(force_id, neighbourhood_id)
        neighbourhood["events"] = self.get_neighbourhood_events(force_id, neighbourhood_id)
        neighbourhood["priorities"] = self.get_neighbourhood_priorities(force_id, neighbourhood_id)
        return neighbourhood


if __name__ == "__main__":
    # Example usage
    api = UKPoliceAPI()

    # List all forces
    print("Police Forces:")
    forces = api.get_forces()
    for force in forces[:5]:
        print(f"  - {force['name']} ({force['id']})")

    # Get crimes near a location (Leicester city centre)
    print("\nRecent crimes near Leicester:")
    dates = api.get_crime_dates()
    if dates:
        crimes = api.get_street_level_crimes(
            lat=52.629729,
            lng=-1.131592,
            date=dates[0]
        )
        print(f"  Found {len(crimes)} crimes in {dates[0]}")

        # Count by category
        categories = {}
        for crime in crimes:
            cat = crime.get("category", "unknown")
            categories[cat] = categories.get(cat, 0) + 1

        print("  By category:")
        for cat, count in sorted(categories.items(), key=lambda x: -x[1])[:5]:
            print(f"    - {cat}: {count}")
