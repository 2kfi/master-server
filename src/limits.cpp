#include <std_include.hpp>

#include "limits.hpp"

#include <utils/env.hpp>
#include <utils/string.hpp>
#include <console.hpp>

namespace limits
{
	namespace
	{
		constexpr std::size_t DEFAULT_MAX_SERVERS_PER_IP = 25;
		constexpr std::size_t DEFAULT_MAX_SERVERS_PER_GAME = 10;
		constexpr std::size_t MAX_REASONABLE_LIMIT = 100000;

		std::size_t parse_limit(const char* name, const std::size_t fallback)
		{
			const auto value = utils::env::get_value(name);
			if (value.empty())
			{
				return fallback;
			}

			errno = 0;
			char* end = nullptr;
			const auto parsed = std::strtoull(value.c_str(), &end, 10);
			if (errno != 0 || end == value.c_str() || *end != '\0' || parsed > MAX_REASONABLE_LIMIT)
			{
				console::warn("Ignoring invalid %s='%s' (expected 0-%zu)", name, value.c_str(),
				              MAX_REASONABLE_LIMIT);
				return fallback;
			}

			return static_cast<std::size_t>(parsed);
		}
	}

	std::size_t max_servers_per_ip()
	{
		static const auto value = parse_limit("AW_MAX_SERVERS_PER_IP", DEFAULT_MAX_SERVERS_PER_IP);
		return value;
	}

	std::size_t max_servers_per_game()
	{
		static const auto value = parse_limit("AW_MAX_SERVERS_PER_GAME", DEFAULT_MAX_SERVERS_PER_GAME);
		return value;
	}
}
