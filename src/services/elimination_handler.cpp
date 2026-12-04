#include <std_include.hpp>
#include "elimination_handler.hpp"

#include <algorithm>
#include <map>
#include <set>
#include <vector>

#include <utils/string.hpp>

#include "limits.hpp"
#include "../console.hpp"

namespace
{
	constexpr auto T7_PROTOCOL = 7;

	std::array bad_names =
	{
		"http",
		"discord.gg",
	};
}

void elimination_handler::run_frame()
{
	using group_key = std::pair<game_type, std::string>;

	struct group_entry
	{
		network::address address;
		std::chrono::high_resolution_clock::time_point heartbeat;
	};

	std::map<group_key, std::vector<group_entry>> groups;

	auto now = std::chrono::high_resolution_clock::now();
	this->get_server().get_server_list().iterate([&](server_list::iteration_context& context)
	{
		auto& server = context.get();
		const auto diff = now - server.heartbeat;

		if ((server.state == game_server::state::pinged && diff > 2min) ||
			(server.state == game_server::state::dead && diff > 2min) ||
			(server.state == game_server::state::can_ping && diff > 15min))
		{
			context.remove();
			return;
		}

		if (server.game == game_type::unknown)
		{
			return;
		}

		if (server.game == game_type::t7 && server.protocol < T7_PROTOCOL)
		{
#ifdef _DEBUG
			console::log("Removing T7 server '%s' because they are using an outdated protocol (%i)", context.get_address().to_string().c_str(), server.protocol);
#endif
			context.remove();
			return;
		}

		const auto name = utils::string::to_lower(server.name);
		for (const auto& entry : bad_names)
		{
			if (name.find(entry) != std::string::npos)
			{
				console::log("Removing server '%s' (%s) because it contains a bad name", server.name.c_str(), context.get_address().to_string().c_str());
				context.remove();
				return;
			}
		}

		groups[{server.game, context.get_address().to_string(false)}].push_back(
			{context.get_address(), server.heartbeat});
	});

	// Enforce the per-game limit by evicting the oldest entries in a stable order. Grouping and
	// victim selection never depend on unordered_map iteration order.
	const auto limit = limits::max_servers_per_game();
	if (limit > 0)
	{
		std::set<std::string> victims;

		for (const auto& [key, entries] : groups)
		{
			if (entries.size() <= limit)
			{
				continue;
			}

			auto sorted = entries;
			std::sort(sorted.begin(), sorted.end(), [](const group_entry& left, const group_entry& right)
			{
				if (left.heartbeat != right.heartbeat)
				{
					return left.heartbeat < right.heartbeat;
				}

				return left.address.to_string() < right.address.to_string();
			});

			const auto excess = sorted.size() - limit;
			for (std::size_t i = 0; i < excess; ++i)
			{
				console::log("Removing server '%s' because it exceeds AW_MAX_SERVERS_PER_GAME (%zu)",
				             sorted[i].address.to_string().c_str(), limit);
				victims.insert(sorted[i].address.to_string());
			}
		}

		if (!victims.empty())
		{
			this->get_server().get_server_list().iterate([&victims](server_list::iteration_context& context)
			{
				if (victims.contains(context.get_address().to_string()))
				{
					context.remove();
				}
			});
		}
	}

	now = std::chrono::high_resolution_clock::now();
	this->get_server().get_client_list().iterate([&](client_list::iteration_context& context)
	{
		auto& client = context.get();
		const auto diff = now - client.heartbeat;

		if (diff > 5min || (!client.registered && diff > 20s))
		{
			context.remove();
		}
	});
}
