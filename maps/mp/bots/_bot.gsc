/*
	_bot
	Author: INeedGames
	Date: 09/26/2020
	The entry point and manager of the bots.
*/

#include common_scripts\utility;
#include maps\mp\_utility;
#include maps\mp\gametypes\_hud_util;
#include maps\mp\bots\_bot_utility;

/*
	Initiates the whole bot scripts.
*/
init()
{
	level.bw_version = "2.3.0";
	
	if ( getdvar( "bots_main" ) == "" )
	{
		setdvar( "bots_main", true );
	}
	
	if ( !getdvarint( "bots_main" ) )
	{
		return;
	}
	
	if ( !wait_for_builtins() )
	{
		println( "FATAL: NO BUILT-INS FOR BOTS" );
	}
	
	if ( getdvar( "bots_main_diag" ) == "" )
		setdvar( "bots_main_diag", 0 );
	if ( getdvar( "bots_diag_summary" ) == "" )
		setdvar( "bots_diag_summary", 0 );
	if ( getdvar( "bots_diag_heartbeat_seconds" ) == "" )
		setdvar( "bots_diag_heartbeat_seconds", 5 );
	BotDiag( "MAPINIT", "map=" + getdvar( "mapname" ) + ";gametype=" + getdvar( "g_gametype" ) );

	if ( getdvar( "bots_telemetry_events" ) == "" )
	{
		setdvar( "bots_telemetry_events", 0 );
	}

	if ( getdvar( "bots_telemetry_event_limit" ) == "" )
	{
		setdvar( "bots_telemetry_event_limit", 32 );
	}

	if ( getdvar( "bots_perf_tactical_budget" ) == "" )
	{
		setdvar( "bots_perf_tactical_budget", 12 );
	}

	if ( getdvar( "bots_adaptive_behavior" ) == "" )
		setdvar( "bots_adaptive_behavior", 0 );
	if ( getdvar( "bots_team_tactics" ) == "" )
		setdvar( "bots_team_tactics", 0 );

	if ( getdvar( "bots_adaptive_tactics" ) == "" )
	{
		setdvar( "bots_adaptive_tactics", 0 );
	}

	if ( getdvar( "bots_perf_preset" ) == "" )
	{
		setdvar( "bots_perf_preset", 0 );
	}

	if ( getdvar( "bots_perf_diag" ) == "" )
	{
		setdvar( "bots_perf_diag", 0 );
	}

	if ( getdvar( "bots_telemetry" ) == "" )
	{
		setdvar( "bots_telemetry", 0 );
	}

	// A reviewed public bundle opts in on fresh installs only. Explicit settings win.
	publicPolicy = "";
	if ( BotBuiltinFileExists( "learned/public_policy.id" ) && BotBuiltinFileExists( "learned/all_all_policy.csv" ) )
	{
		publicPolicy = BotBuiltinFileRead( "learned/public_policy.id" );
		if ( !isdefined( publicPolicy ) )
			publicPolicy = "";
	}
	if ( getdvar( "bots_learned_policy" ) == "" )
		setdvar( "bots_learned_policy", publicPolicy != "" );
	if ( getdvar( "bots_learned_policy_influence" ) == "" )
		setdvar( "bots_learned_policy_influence", 10 );
	if ( getdvar( "bots_policy_diag" ) == "" )
		setdvar( "bots_policy_diag", 0 );
	if ( getdvar( "bots_policy_id" ) == "" )
	{
		if ( publicPolicy != "" )
			setdvar( "bots_policy_id", publicPolicy );
		else
			setdvar( "bots_policy_id", "unlabelled" );
	}
	if ( getdvar( "bots_trace_id" ) == "" )
		setdvar( "bots_trace_id", 0 ); // opt-in match-local bot telemetry ID

	if ( getdvar( "bots_telemetry_baseline" ) == "" )
		setdvar( "bots_telemetry_baseline", 0 );

	if ( getdvar( "bots_telemetry_extended" ) == "" )
		setdvar( "bots_telemetry_extended", 0 );

	if ( getdvar( "bots_telemetry_ms" ) == "" )
	{
		setdvar( "bots_telemetry_ms", 1000 );
	}

	if ( getdvar( "bots_learned_combat" ) == "" )
	{
		setdvar( "bots_learned_combat", 0 );
	}
	if ( getdvar( "bots_learned_combat_influence" ) == "" )
	{
		setdvar( "bots_learned_combat_influence", 20 );
	}

	if ( getdvar( "bots_learned_routes" ) == "" )
	{
		setdvar( "bots_learned_routes", 0 );
	}

	if ( getdvar( "bots_learned_influence" ) == "" )
	{
		setdvar( "bots_learned_influence", 20 );
	}

	if ( getdvar( "bots_nav_check_ms" ) == "" )
	{
		setdvar( "bots_nav_check_ms", 2000 );
	}
	
	if ( getdvar( "bots_nav_penalty_ms" ) == "" )
	{
		setdvar( "bots_nav_penalty_ms", 15000 );
	}
	
	if ( getdvar( "bots_nav_penalty_cost" ) == "" )
	{
		setdvar( "bots_nav_penalty_cost", 12 );
	}
	
	if ( getdvar( "bots_nav_diag" ) == "" )
	{
		setdvar( "bots_nav_diag", 0 );
	}
	
	if ( getdvar( "bots_personality" ) == "" )
	{
		setdvar( "bots_personality", 0 );
	}

	if ( getdvar( "bots_personality_natural" ) == "" )
	{
		setdvar( "bots_personality_natural", 0 );
	}

	if ( getdvar( "bots_personality_tactics" ) == "" )
	{
		setdvar( "bots_personality_tactics", 0 );
	}

	if ( getdvar( "bots_personality_diag" ) == "" )
	{
		setdvar( "bots_personality_diag", 0 );
	}

	if ( getdvar( "bots_combat_reload" ) == "" )
	{
		setdvar( "bots_combat_reload", 0 );
	}
	
	if ( getdvar( "bots_human_perception" ) == "" )
		setdvar( "bots_human_perception", 0 );
	
	if ( getdvar( "bots_human_vision_dot" ) == "" )
		setdvar( "bots_human_vision_dot", 0.65 );
	
	if ( getdvar( "bots_human_vision_range" ) == "" )
		setdvar( "bots_human_vision_range", 3500 );
	
	if ( getdvar( "bots_human_reaction_ms" ) == "" )
		setdvar( "bots_human_reaction_ms", 300 );
	
	if ( getdvar( "bots_human_turn_rate" ) == "" )
		setdvar( "bots_human_turn_rate", 300 );

	if ( getdvar( "bots_human_memory_ms" ) == "" )
		setdvar( "bots_human_memory_ms", 3000 );

	if ( getdvar( "bots_human_peripheral" ) == "" )
		setdvar( "bots_human_peripheral", 1 );

	if ( getdvar( "bots_human_partial_visibility" ) == "" )
		setdvar( "bots_human_partial_visibility", 1 );

	if ( getdvar( "bots_human_weapon_vision" ) == "" )
		setdvar( "bots_human_weapon_vision", 1 );
	
	if ( getdvar( "bots_combat_cover" ) == "" )
	{
		setdvar( "bots_combat_cover", 0 );
	}
	
	if ( getdvar( "bots_combat_flank" ) == "" )
	{
		setdvar( "bots_combat_flank", 0 );
	}
	
	if ( getdvar( "bots_combat_nade" ) == "" )
	{
		setdvar( "bots_combat_nade", 0 );
	}
	
	if ( getdvar( "bots_combat_retreat" ) == "" )
	{
		setdvar( "bots_combat_retreat", 0 );
	}
	
	if ( getdvar( "bots_combat_diag" ) == "" )
	{
		setdvar( "bots_combat_diag", 0 );
	}
	
	if ( getdvar( "bots_combat_hearing" ) == "" )
	{
		setdvar( "bots_combat_hearing", 0 );
	}
	
	if ( getdvar( "bots_combat_multi_cover" ) == "" )
	{
		setdvar( "bots_combat_multi_cover", 0 );
	}
	
	if ( getdvar( "bots_combat_danger_memory" ) == "" )
	{
		setdvar( "bots_combat_danger_memory", 0 );
	}
	
	if ( getdvar( "bots_combat_spacing" ) == "" )
	{
		setdvar( "bots_combat_spacing", 0 );
	}
	
	thread load_waypoints();
	thread hook_callbacks();
	
	if ( getdvar( "bots_main_GUIDs" ) == "" )
	{
		setdvar( "bots_main_GUIDs", "" ); // guids of players who will be given host powers, comma seperated
	}
	
	if ( getdvar( "bots_main_firstIsHost" ) == "" )
	{
		setdvar( "bots_main_firstIsHost", false ); // first play to connect is a host
	}
	
	if ( getdvar( "bots_main_waitForHostTime" ) == "" )
	{
		setdvar( "bots_main_waitForHostTime", 10.0 ); // how long to wait to wait for the host player
	}
	
	if ( getdvar( "bots_main_awareness_quality" ) == "" )
	{
		setdvar( "bots_main_awareness_quality", 0 );
	}
	
	updateTargetUpdateInterval();
	thread target_burst_limit();
	
	if ( getdvar( "bots_main_kickBotsAtEnd" ) == "" )
	{
		setdvar( "bots_main_kickBotsAtEnd", false ); // kicks the bots at game end
	}
	
	if ( getdvar( "bots_manage_add" ) == "" )
	{
		setdvar( "bots_manage_add", 0 ); // amount of bots to add to the game
	}
	
	if ( getdvar( "bots_manage_fill" ) == "" )
	{
		setdvar( "bots_manage_fill", 0 ); // amount of bots to maintain
	}
	
	if ( getdvar( "bots_manage_fill_spec" ) == "" )
	{
		setdvar( "bots_manage_fill_spec", true ); // to count for fill if player is on spec team
	}
	
	if ( getdvar( "bots_manage_fill_mode" ) == "" )
	{
		setdvar( "bots_manage_fill_mode", 0 ); // fill mode, 0 adds everyone, 1 just bots, 2 maintains at maps, 3 is 2 with 1
	}
	
	if ( getdvar( "bots_manage_fill_kick" ) == "" )
	{
		setdvar( "bots_manage_fill_kick", false ); // kick bots if too many
	}
	
	if ( getdvar( "bots_manage_fill_watchplayers" ) == "" )
	{
		setdvar( "bots_manage_fill_watchplayers", false ); // add bots when player exists, kick if not
	}
	
	if ( getdvar( "bots_team" ) == "" )
	{
		setdvar( "bots_team", "autoassign" ); // which team for bots to join
	}
	
	if ( getdvar( "bots_team_amount" ) == "" )
	{
		setdvar( "bots_team_amount", 0 ); // amount of bots on axis team
	}
	
	if ( getdvar( "bots_team_force" ) == "" )
	{
		setdvar( "bots_team_force", false ); // force bots on team
	}
	
	if ( getdvar( "bots_team_mode" ) == "" )
	{
		setdvar( "bots_team_mode", 0 ); // counts just bots when 1
	}
	
	if ( getdvar( "bots_skill" ) == "" )
	{
		setdvar( "bots_skill", 0 ); // 0 is random, 1 is easy 7 is hard, 8 is custom, 9 is completely random
	}
	
	if ( getdvar( "bots_skill_axis_hard" ) == "" )
	{
		setdvar( "bots_skill_axis_hard", 0 ); // amount of hard bots on axis team
	}
	
	if ( getdvar( "bots_skill_axis_med" ) == "" )
	{
		setdvar( "bots_skill_axis_med", 0 );
	}
	
	if ( getdvar( "bots_skill_allies_hard" ) == "" )
	{
		setdvar( "bots_skill_allies_hard", 0 );
	}
	
	if ( getdvar( "bots_skill_allies_med" ) == "" )
	{
		setdvar( "bots_skill_allies_med", 0 );
	}
	
	if ( getdvar( "bots_skill_min" ) == "" )
	{
		setdvar( "bots_skill_min", 1 );
	}
	
	if ( getdvar( "bots_skill_max" ) == "" )
	{
		setdvar( "bots_skill_max", 7 );
	}
	
	if ( getdvar( "bots_loadout_reasonable" ) == "" ) // filter out the bad 'guns' and perks
	{
		setdvar( "bots_loadout_reasonable", false );
	}
	
	if ( getdvar( "bots_loadout_allow_op" ) == "" ) // allows jug, marty and laststand
	{
		setdvar( "bots_loadout_allow_op", true );
	}
	
	if ( getdvar( "bots_loadout_rank" ) == "" ) // what rank the bots should be around, -1 is around the players, 0 is all random
	{
		setdvar( "bots_loadout_rank", -1 );
	}
	
	if ( getdvar( "bots_loadout_prestige" ) == "" ) // what pretige the bots will be, -1 is the players, -2 is random
	{
		setdvar( "bots_loadout_prestige", -1 );
	}
	
	if ( getdvar( "bots_play_move" ) == "" ) // bots move
	{
		setdvar( "bots_play_move", true );
	}
	
	if ( getdvar( "bots_play_knife" ) == "" ) // bots knife
	{
		setdvar( "bots_play_knife", true );
	}
	
	if ( getdvar( "bots_play_fire" ) == "" ) // bots fire
	{
		setdvar( "bots_play_fire", true );
	}
	
	if ( getdvar( "bots_play_nade" ) == "" ) // bots grenade
	{
		setdvar( "bots_play_nade", true );
	}
	
	if ( getdvar( "bots_play_take_carepackages" ) == "" ) // bots take carepackages
	{
		setdvar( "bots_play_take_carepackages", true );
	}
	
	if ( getdvar( "bots_play_obj" ) == "" ) // bots play the obj
	{
		setdvar( "bots_play_obj", true );
	}
	
	if ( getdvar( "bots_play_camp" ) == "" ) // bots camp and follow
	{
		setdvar( "bots_play_camp", true );
	}
	
	if ( getdvar( "bots_play_jumpdrop" ) == "" ) // bots jump and dropshot
	{
		setdvar( "bots_play_jumpdrop", true );
	}
	
	if ( getdvar( "bots_play_target_other" ) == "" ) // bot target non play ents (vehicles)
	{
		setdvar( "bots_play_target_other", true );
	}
	
	if ( getdvar( "bots_play_killstreak" ) == "" ) // bot use killstreaks
	{
		setdvar( "bots_play_killstreak", true );
	}
	
	if ( getdvar( "bots_play_ads" ) == "" ) // bot ads
	{
		setdvar( "bots_play_ads", true );
	}
	
	if ( getdvar( "bots_play_aim" ) == "" )
	{
		setdvar( "bots_play_aim", true );
	}
	
	if ( !isdefined( game[ "botWarfare" ] ) )
	{
		game[ "botWarfare" ] = true;
		game[ "botWarfareInitTime" ] = gettime();
	}
	
	level.bot_inittime = gettime();
	
	level.defuseobject = undefined;
	level.bots_smokelist = List();
	level.bots_fraglist = List();
	
	level.bots_minsprintdistance = 315;
	level.bots_minsprintdistance *= level.bots_minsprintdistance;
	level.bots_mingrenadedistance = 256;
	level.bots_mingrenadedistance *= level.bots_mingrenadedistance;
	level.bots_maxgrenadedistance = 1024;
	level.bots_maxgrenadedistance *= level.bots_maxgrenadedistance;
	level.bots_maxknifedistance = 128;
	level.bots_maxknifedistance *= level.bots_maxknifedistance;
	level.bots_goaldistance = 27.5;
	level.bots_goaldistance *= level.bots_goaldistance;
	level.bots_noadsdistance = 200;
	level.bots_noadsdistance *= level.bots_noadsdistance;
	level.bots_maxshotgundistance = 500;
	level.bots_maxshotgundistance *= level.bots_maxshotgundistance;
	level.bots_listendist = 100;
	
	level.smokeradius = 255;
	
	level.bots = [];
	
	level.bots_fullautoguns = [];
	level.bots_fullautoguns[ "aa12" ] = true;
	level.bots_fullautoguns[ "ak47" ] = true;
	level.bots_fullautoguns[ "aug" ] = true;
	level.bots_fullautoguns[ "fn2000" ] = true;
	level.bots_fullautoguns[ "glock" ] = true;
	level.bots_fullautoguns[ "kriss" ] = true;
	level.bots_fullautoguns[ "m4" ] = true;
	level.bots_fullautoguns[ "m240" ] = true;
	level.bots_fullautoguns[ "masada" ] = true;
	level.bots_fullautoguns[ "mg4" ] = true;
	level.bots_fullautoguns[ "mp5k" ] = true;
	level.bots_fullautoguns[ "p90" ] = true;
	level.bots_fullautoguns[ "pp2000" ] = true;
	level.bots_fullautoguns[ "rpd" ] = true;
	level.bots_fullautoguns[ "sa80" ] = true;
	level.bots_fullautoguns[ "scar" ] = true;
	level.bots_fullautoguns[ "tavor" ] = true;
	level.bots_fullautoguns[ "tmp" ] = true;
	level.bots_fullautoguns[ "ump45" ] = true;
	level.bots_fullautoguns[ "uzi" ] = true;
	
	level.bots_fullautoguns[ "ac130" ] = true;
	level.bots_fullautoguns[ "heli" ] = true;
	
	level.bots_fullautoguns[ "ak47classic" ] = true;
	level.bots_fullautoguns[ "ak74u" ] = true;
	level.bots_fullautoguns[ "peacekeeper" ] = true;
	
	level thread fixGamemodes();
	level thread fixPredMissile();
	
	if ( getdvar( "bots_personality_named" ) == "" )
		setdvar( "bots_personality_named", 0 );

	if ( getdvar( "bots_air_shelter" ) == "" )
		setdvar( "bots_air_shelter", 0 );

	if ( getdvar( "bots_streak_preserve" ) == "" )
		setdvar( "bots_streak_preserve", 0 );

	if ( getdvar( "bots_streak_priority" ) == "" )
		setdvar( "bots_streak_priority", 0 );

	if ( getdvar( "bots_telemetry_context" ) == "" )
		setdvar( "bots_telemetry_context", 0 );

	if ( getdvar( "bots_human_fairness" ) == "" )
		setdvar( "bots_human_fairness", 0 );

	if ( getdvar( "bots_skill_awareness" ) == "" )
		setdvar( "bots_skill_awareness", 0 );

	loadNamedPersonalities();
	level thread onPlayerConnect();
	level thread addNotifyOnAirdrops();
	level thread watchScrabler();
	
	level thread handleBots();
	level thread onPlayerChat();
	level thread telemetryLoop();
	level thread performanceReportLoop();
	level thread BotDiagWatchdog();
	
	array_thread( getentarray( "misc_turret", "classname" ), ::turret_monitoruse_watcher );
}

/*
	Limit the amount of bots that can target a player at once.
*/
target_burst_limit()
{
	level.bots_target_burst_count = 0;
	
	level.bots_target_burst_queue = spawnstruct();
	level.bots_target_burst_queue.head = undefined;
	level.bots_target_burst_queue.tail = undefined;
	
	for ( ;; )
	{
		wait level.bots_target_burst_update_interval;
		
		level.bots_target_burst_count = 0;
		count = 0;
		
		while ( isdefined( level.bots_target_burst_queue.head ) )
		{
			old = level.bots_target_burst_queue.head;
			level.bots_target_burst_queue.head = old.next;
			old.next = undefined; // Release the rest of the queue.
			
			if ( !isdefined( level.bots_target_burst_queue.head ) )
			{
				level.bots_target_burst_queue.tail = undefined;
			}
			
			if ( isdefined( old.player ) )
			{
				old.player notify( "target_burst_limit" );
			}
			
			count++;
			
			if ( count >= level.bots_target_burst_limit )
			{
				break;
			}
		}
	}
}

/*

*/
updateTargetUpdateInterval()
{
	quality = getdvarint( "bots_main_awareness_quality" );
	
	if ( quality == 0 )
	{
		level.bots_target_update_interval = 0.05;
		level.bots_target_burst_limit = 18;
		level.bots_target_burst_update_interval = 0.05;
		level.bots_target_more_than_head = true;
	}
	else if ( quality == 1 )
	{
		level.bots_target_update_interval = 0.1;
		level.bots_target_burst_limit = 12;
		level.bots_target_burst_update_interval = 0.05;
		level.bots_target_more_than_head = true;
	}
	else if ( quality == 2 )
	{
		level.bots_target_update_interval = 0.2;
		level.bots_target_burst_limit = 6;
		level.bots_target_burst_update_interval = 0.05;
		level.bots_target_more_than_head = true;
	}
	else if ( quality == 3 )
	{
		level.bots_target_update_interval = 0.4;
		level.bots_target_burst_limit = 3;
		level.bots_target_burst_update_interval = 0.05;
		level.bots_target_more_than_head = false;
	}
	else
	{
		level.bots_target_update_interval = 0.8;
		level.bots_target_burst_limit = 1;
		level.bots_target_burst_update_interval = 0.1;
		level.bots_target_more_than_head = false;
	}
}

/*
	Change func pointer to ours, so that we can link the player ref to the rocket
*/
fixPredMissile()
{
	for ( i = 0; i < 19; i++ )
	{
		if ( isdefined( level.killstreakfuncs ) && isdefined( level.killstreakfuncs[ "predator_missile" ] ) )
		{
			level.killstreakfuncs[ "predator_missile" ] = ::tryUsePredatorMissileFix;
			break;
		}
		
		wait 0.05;
	}
}

/*
	Starts the threads for bots.
*/
handleBots()
{
	level thread teamBots();
	level thread diffBots();
	level addBots();
	
	while ( !level.intermission )
	{
		wait 0.05;
	}
	
	setdvar( "bots_manage_add", getBotArray().size );
	
	if ( !getdvarint( "bots_main_kickBotsAtEnd" ) )
	{
		return;
	}
	
	bots = getBotArray();
	
	for ( i = 0; i < bots.size; i++ )
	{
		kick( bots[ i ] getentitynumber(), "EXE_PLAYERKICKED" );
	}
}

/*
	The hook callback for when any player becomes damaged.
*/
onPlayerDamage( eInflictor, eAttacker, iDamage, iDFlags, sMeansOfDeath, sWeapon, vPoint, vDir, sHitLoc, timeOffset )
{
	if ( getdvarint( "bots_telemetry_events" ) && getdvarint( "bots_telemetry" ) )
		self telemetryCombatEvent( eAttacker, iDamage, "damage" );

	if ( self is_bot() )
	{
		self maps\mp\bots\_bot_internal::onDamage( eInflictor, eAttacker, iDamage, iDFlags, sMeansOfDeath, sWeapon, vPoint, vDir, sHitLoc, timeOffset );
		self maps\mp\bots\_bot_script::onDamage( eInflictor, eAttacker, iDamage, iDFlags, sMeansOfDeath, sWeapon, vPoint, vDir, sHitLoc, timeOffset );
	}
	
	self [[ level.prevcallbackplayerdamage ]]( eInflictor, eAttacker, iDamage, iDFlags, sMeansOfDeath, sWeapon, vPoint, vDir, sHitLoc, timeOffset );
}

/*
	The hook callback when any player gets killed.
*/
onPlayerKilled( eInflictor, eAttacker, iDamage, sMeansOfDeath, sWeapon, vDir, sHitLoc, timeOffset, deathAnimDuration )
{
	// Count lifetime kills as a kill-feed proxy, not engine reward progress.
	self.bw_life_streak = 0;
	if ( isdefined( eAttacker ) && isplayer( eAttacker ) && eAttacker != self && ( !level.teambased || ( isdefined( self.team ) && isdefined( eAttacker.team ) && self.team != eAttacker.team ) ) )
	{
		if ( !isdefined( eAttacker.bw_life_streak ) )
			eAttacker.bw_life_streak = 0;
		eAttacker.bw_life_streak++;
	}
	if ( getdvarint( "bots_telemetry_events" ) && getdvarint( "bots_telemetry" ) )
		self telemetryCombatEvent( eAttacker, iDamage, "death" );

	if ( isdefined( eAttacker ) && isplayer( eAttacker ) && eAttacker != self && ( !level.teambased || ( isdefined( self.team ) && isdefined( eAttacker.team ) && self.team != eAttacker.team ) ) )
	{
		if ( getdvarint( "bots_adaptive_behavior" ) && eAttacker is_bot() && isdefined( eAttacker.bot ) )
		{
			eAttacker.bot.adaptive_last_kill = gettime();
		}
		if ( getdvarint( "bots_team_tactics" ) && level.teambased && self is_bot() && ( self.team == "axis" || self.team == "allies" ) )
		{
			if ( !isdefined( level.bw_team_danger ) )
				level.bw_team_danger = [];
			entry = spawnstruct();
			entry.pos = self.origin;
			entry.time = gettime();
			level.bw_team_danger[ self.team ] = entry;
		}
	}

	if ( self is_bot() )
	{
		self maps\mp\bots\_bot_internal::onKilled( eInflictor, eAttacker, iDamage, sMeansOfDeath, sWeapon, vDir, sHitLoc, timeOffset, deathAnimDuration );
		self maps\mp\bots\_bot_script::onKilled( eInflictor, eAttacker, iDamage, sMeansOfDeath, sWeapon, vDir, sHitLoc, timeOffset, deathAnimDuration );
	}
	
	self [[ level.prevcallbackplayerkilled ]]( eInflictor, eAttacker, iDamage, sMeansOfDeath, sWeapon, vDir, sHitLoc, timeOffset, deathAnimDuration );
}

/*
	Starts the callbacks.
*/
hook_callbacks()
{
	level waittill( "prematch_over" ); // iw4madmin waits this long for some reason...
	wait 0.05; // so we need to be one frame after it sets up its callbacks.
	level.prevcallbackplayerdamage = level.callbackplayerdamage;
	level.callbackplayerdamage = ::onPlayerDamage;
	
	level.prevcallbackplayerkilled = level.callbackplayerkilled;
	level.callbackplayerkilled = ::onPlayerKilled;
}

/*
	Fixes gamemodes when level starts.
*/
fixGamemodes()
{
	for ( i = 0; i < 19; i++ )
	{
		if ( isdefined( level.bombzones ) && level.gametype == "sd" )
		{
			for ( i = 0; i < level.bombzones.size; i++ )
			{
				level.bombzones[ i ].onuse = ::onUsePlantObjectFix;
			}
			
			break;
		}
		
		if ( isdefined( level.radios ) && level.gametype == "koth" )
		{
			level thread fixKoth();
			
			break;
		}
		
		if ( isdefined( level.bombzones ) && level.gametype == "dd" )
		{
			level thread fixDem();
			
			break;
		}
		
		wait 0.05;
	}
}

/*
	Converts t5 dd to iw4
*/
fixDem()
{
	for ( ;; )
	{
		level.bombaplanted = level.aplanted;
		level.bombbplanted = level.bplanted;
		
		for ( i = 0; i < level.bombzones.size; i++ )
		{
			bombzone = level.bombzones[ i ];
			
			if ( isdefined( bombzone.trigger.trigger_off ) )
			{
				bombzone.bombexploded = true;
			}
			else
			{
				bombzone.bombexploded = undefined;
			}
		}
		
		wait 0.05;
	}
}

/*
	Fixes the king of the hill headquarters obj
*/
fixKoth()
{
	level.radio = undefined;
	
	for ( ;; )
	{
		wait 0.05;
		
		if ( !isdefined( level.radioobject ) )
		{
			continue;
		}
		
		for ( i = level.radios.size - 1; i >= 0; i-- )
		{
			if ( level.radioobject != level.radios[ i ].gameobject )
			{
				continue;
			}
			
			level.radio = level.radios[ i ];
			break;
		}
		
		while ( isdefined( level.radioobject ) && level.radio.gameobject == level.radioobject )
		{
			wait 0.05;
		}
	}
}

/*
	Adds a notify when the airdrop is dropped
*/
addNotifyOnAirdrops_loop()
{
	dropCrates = getentarray( "care_package", "targetname" );
	
	for ( i = dropCrates.size - 1; i >= 0; i-- )
	{
		airdrop = dropCrates[ i ];
		
		if ( isdefined( airdrop.doingphysics ) )
		{
			continue;
		}
		
		airdrop.doingphysics = true;
		airdrop thread doNotifyOnAirdrop();
	}
}

/*
	Adds a notify when the airdrop is dropped
*/
addNotifyOnAirdrops()
{
	for ( ;; )
	{
		wait 1;
		addNotifyOnAirdrops_loop();
	}
}

/*
	Does the notify
*/
doNotifyOnAirdrop()
{
	self endon( "death" );
	self waittill( "physics_finished" );
	
	self.doingphysics = false;
	
	if ( isdefined( self.owner ) )
	{
		self.owner notify( "crate_physics_done" );
	}
	
	self thread onCarepackageCaptured();
}

/*
	Waits to be captured
*/
onCarepackageCaptured()
{
	self endon( "death" );
	
	self waittill( "captured", player );
	
	if ( isdefined( self.owner ) && self.owner is_bot() )
	{
		self.owner BotNotifyBotEvent( "crate_cap", "captured", self, player );
	}
}

/*
	Thread when any player connects. Starts the threads needed.
*/
onPlayerConnect()
{
	for ( ;; )
	{
		level waittill( "connected", player );
		
		player.bot_isscrambled = false;
		
		player thread onGrenadeFire();
		player thread onWeaponFired();
		player thread telemetryLifeWatcher();
		
		player thread connected();
	}
}

/*
	Watches players with scrambler perk
*/
watchScrabler_loop()
{
	for ( i = level.players.size - 1; i >= 0; i-- )
	{
		player = level.players[ i ];
		player.bot_isscrambled = false;
	}
	
	for ( i = level.players.size - 1; i >= 0; i-- )
	{
		player = level.players[ i ];
		
		if ( !player _hasperk( "specialty_localjammer" ) || !isreallyalive( player ) )
		{
			continue;
		}
		
		if ( player isemped() )
		{
			continue;
		}
		
		for ( h = level.players.size - 1; h >= 0; h-- )
		{
			player2 = level.players[ h ];
			
			if ( player2 == player )
			{
				continue;
			}
			
			if ( level.teambased && player2.team == player.team )
			{
				continue;
			}
			
			if ( distancesquared( player2.origin, player.origin ) > 256 * 256 )
			{
				continue;
			}
			
			player2.bot_isscrambled = true;
		}
	}
}

/*
	Watches players with scrambler perk
*/
watchScrabler()
{
	for ( ;; )
	{
		wait 1;
		
		watchScrabler_loop();
	}
}

/*
	When a bot disconnects.
*/
onDisconnectPlayer()
{
	name = self.name;
	
	self waittill( "disconnect" );
	waittillframeend;
	
	for ( i = 0; i < level.bots.size; i++ )
	{
		bot = level.bots[ i ];
		bot BotNotifyBotEvent( "connection", "disconnected", self, name );
	}
}

/*
	When a bot disconnects.
*/
onDisconnect()
{
	self waittill( "disconnect" );
	
	level.bots = array_remove( level.bots, self );
}

/*
	Called when a player connects.
*/
connected()
{
	self endon( "disconnect" );
	
	for ( i = 0; i < level.bots.size; i++ )
	{
		bot = level.bots[ i ];
		bot BotNotifyBotEvent( "connection", "connected", self, self.name );
	}
	
	self thread onDisconnectPlayer();
	
	if ( !isdefined( self.pers[ "bot_host" ] ) )
	{
		self thread doHostCheck();
	}
	
	if ( !self is_bot() )
	{
		return;
	}
	
	if ( !isdefined( self.pers[ "isBot" ] ) )
	{
		// fast_restart occured...
		self.pers[ "isBot" ] = true;
	}
	
	if ( !isdefined( self.pers[ "isBotWarfare" ] ) )
	{
		self.pers[ "isBotWarfare" ] = true;
		self thread added();
	}
	
	self thread maps\mp\bots\_bot_internal::connected();
	self thread maps\mp\bots\_bot_script::connected();
	
	level.bots[ level.bots.size ] = self;
	self thread onDisconnect();
	
	self thread watchBotDebugEvent();
	
	waittillframeend; // wait for waittills to process
	level notify( "bot_connected", self );
}

/*
	DEBUG
*/
watchBotDebugEvent()
{
	self endon( "disconnect" );
	
	for ( ;; )
	{
		self waittill( "bot_event", msg, str, b, c, d, e, f, g );
		
		if ( getdvarint( "bots_main_debug" ) >= 2 )
		{
			big_str = "Bot Warfare debug: " + self.name + ": " + msg;
			
			if ( isdefined( str ) && isstring( str ) )
			{
				big_str += ", " + str;
			}
			
			if ( isdefined( b ) && isstring( b ) )
			{
				big_str += ", " + b;
			}
			
			if ( isdefined( c ) && isstring( c ) )
			{
				big_str += ", " + c;
			}
			
			if ( isdefined( d ) && isstring( d ) )
			{
				big_str += ", " + d;
			}
			
			if ( isdefined( e ) && isstring( e ) )
			{
				big_str += ", " + e;
			}
			
			if ( isdefined( f ) && isstring( f ) )
			{
				big_str += ", " + f;
			}
			
			if ( isdefined( g ) && isstring( g ) )
			{
				big_str += ", " + g;
			}
			
			BotBuiltinPrintConsole( big_str );
		}
		else if ( msg == "debug" && getdvarint( "bots_main_debug" ) )
		{
			BotBuiltinPrintConsole( "Bot Warfare debug: " + self.name + ": " + str );
		}
	}
}

/*
	When a bot gets added into the game.
*/
added()
{
	self endon( "disconnect" );
	
	self thread maps\mp\bots\_bot_internal::added();
	self thread maps\mp\bots\_bot_script::added();
}

/*
	Adds a bot to the game.
*/
add_bot()
{
	bot = addtestclient();
	
	if ( isdefined( bot ) )
	{
		bot.pers[ "isBot" ] = true;
		bot.pers[ "isBotWarfare" ] = true;
		bot thread added();
	}
}

/*
	A server thread for monitoring all bot's difficulty levels for custom server settings.
*/
diffBots_loop()
{
	var_allies_hard = getdvarint( "bots_skill_allies_hard" );
	var_allies_med = getdvarint( "bots_skill_allies_med" );
	var_axis_hard = getdvarint( "bots_skill_axis_hard" );
	var_axis_med = getdvarint( "bots_skill_axis_med" );
	var_skill = getdvarint( "bots_skill" );
	
	allies_hard = 0;
	allies_med = 0;
	axis_hard = 0;
	axis_med = 0;
	
	if ( var_skill == 8 )
	{
		playercount = level.players.size;
		
		for ( i = 0; i < playercount; i++ )
		{
			player = level.players[ i ];
			
			if ( !isdefined( player.team ) )
			{
				continue;
			}
			
			if ( !player is_bot() || !isdefined( player.bot_pers ) )
			{
				continue;
			}
			
			if ( player.team == "axis" )
			{
				if ( axis_hard < var_axis_hard )
				{
					axis_hard++;
					player.bot_pers.skill.base = 7;
				}
				else if ( axis_med < var_axis_med )
				{
					axis_med++;
					player.bot_pers.skill.base = 4;
				}
				else
				{
					player.bot_pers.skill.base = 1;
				}
			}
			else if ( player.team == "allies" )
			{
				if ( allies_hard < var_allies_hard )
				{
					allies_hard++;
					player.bot_pers.skill.base = 7;
				}
				else if ( allies_med < var_allies_med )
				{
					allies_med++;
					player.bot_pers.skill.base = 4;
				}
				else
				{
					player.bot_pers.skill.base = 1;
				}
			}
		}
	}
	else if ( var_skill != 0 && var_skill != 9 )
	{
		playercount = level.players.size;
		
		for ( i = 0; i < playercount; i++ )
		{
			player = level.players[ i ];
			
			if ( !player is_bot() )
			{
				continue;
			}
			
			player.bot_pers.skill.base = var_skill;
		}
	}
	
	playercount = level.players.size;
	min_diff = getdvarint( "bots_skill_min" );
	max_diff = getdvarint( "bots_skill_max" );
	
	for ( i = 0; i < playercount; i++ )
	{
		player = level.players[ i ];
		
		if ( !player is_bot() )
		{
			continue;
		}
		
		player.bot_pers.skill.base = int( clamp( player.bot_pers.skill.base, min_diff, max_diff ) );
	}
}

/*
	A server thread for monitoring all bot's difficulty levels for custom server settings.
*/
diffBots()
{
	for ( ;; )
	{
		wait 1.5;
		
		diffBots_loop();
	}
}

/*
	A server thread for monitoring all bot's teams for custom server settings.
*/
teamBots_loop()
{
	teamAmount = getdvarint( "bots_team_amount" );
	toTeam = getdvar( "bots_team" );
	
	alliesbots = 0;
	alliesplayers = 0;
	axisbots = 0;
	axisplayers = 0;
	
	playercount = level.players.size;
	
	for ( i = 0; i < playercount; i++ )
	{
		player = level.players[ i ];
		
		if ( !isdefined( player.team ) )
		{
			continue;
		}
		
		if ( player is_bot() )
		{
			if ( player.team == "allies" )
			{
				alliesbots++;
			}
			else if ( player.team == "axis" )
			{
				axisbots++;
			}
		}
		else
		{
			if ( player.team == "allies" )
			{
				alliesplayers++;
			}
			else if ( player.team == "axis" )
			{
				axisplayers++;
			}
		}
	}
	
	allies = alliesbots;
	axis = axisbots;
	
	if ( !getdvarint( "bots_team_mode" ) )
	{
		allies += alliesplayers;
		axis += axisplayers;
	}
	
	if ( toTeam != "custom" )
	{
		if ( getdvarint( "bots_team_force" ) )
		{
			if ( toTeam == "autoassign" )
			{
				if ( abs( axis - allies ) > 1 )
				{
					toTeam = "axis";
					
					if ( axis > allies )
					{
						toTeam = "allies";
					}
				}
			}
			
			if ( toTeam != "autoassign" )
			{
				playercount = level.players.size;
				
				for ( i = 0; i < playercount; i++ )
				{
					player = level.players[ i ];
					
					if ( !isdefined( player.team ) )
					{
						continue;
					}
					
					if ( !player is_bot() )
					{
						continue;
					}
					
					if ( player.team == toTeam )
					{
						continue;
					}
					
					if ( toTeam == "allies" )
					{
						player thread [[ level.allies ]]();
					}
					else if ( toTeam == "axis" )
					{
						player thread [[ level.axis ]]();
					}
					else
					{
						player thread [[ level.spectator ]]();
					}
					
					break;
				}
			}
		}
	}
	else
	{
		playercount = level.players.size;
		
		for ( i = 0; i < playercount; i++ )
		{
			player = level.players[ i ];
			
			if ( !isdefined( player.team ) )
			{
				continue;
			}
			
			if ( !player is_bot() )
			{
				continue;
			}
			
			if ( player.team == "axis" )
			{
				if ( axis > teamAmount )
				{
					player thread [[ level.allies ]]();
					break;
				}
			}
			else
			{
				if ( axis < teamAmount )
				{
					player thread [[ level.axis ]]();
					break;
				}
				else if ( player.team != "allies" )
				{
					player thread [[ level.allies ]]();
					break;
				}
			}
		}
	}
}

/*
	A server thread for monitoring all bot's teams for custom server settings.
*/
teamBots()
{
	for ( ;; )
	{
		wait 1.5;
		teamBots_loop();
	}
}

/*
	A server thread for monitoring all bot's in game. Will add and kick bots according to server settings.
*/
addBots_loop()
{
	botsToAdd = getdvarint( "bots_manage_add" );
	
	if ( botsToAdd > 0 )
	{
		setdvar( "bots_manage_add", 0 );
		
		if ( botsToAdd > 64 )
		{
			botsToAdd = 64;
		}
		
		for ( ; botsToAdd > 0; botsToAdd-- )
		{
			level add_bot();
			wait 0.25;
		}
	}
	
	fillMode = getdvarint( "bots_manage_fill_mode" );
	
	if ( fillMode == 2 || fillMode == 3 || fillMode == 5 )
	{
		setdvar( "bots_manage_fill", getGoodMapAmount() );
	}
	
	fillAmount = getdvarint( "bots_manage_fill" );
	
	players = 0;
	bots = 0;
	spec = 0;
	axisplayers = 0;
	alliesplayers = 0;
	
	playercount = level.players.size;
	
	for ( i = 0; i < playercount; i++ )
	{
		player = level.players[ i ];
		
		if ( player is_bot() )
		{
			bots++;
		}
		else if ( !isdefined( player.team ) || ( player.team != "axis" && player.team != "allies" ) )
		{
			spec++;
		}
		else
		{
			players++;
			
			if ( player.team == "axis" )
			{
				axisplayers++;
			}
			else if ( player.team == "allies" )
			{
				alliesplayers++;
			}
		}
	}
	
	if ( getdvarint( "bots_manage_fill_spec" ) )
	{
		players += spec;
	}
	
	if ( !randomint( 999 ) )
	{
		setdvar( "testclients_doreload", true );
		wait 0.1;
		setdvar( "testclients_doreload", false );
		doExtraCheck();
	}
	
	amount = bots;
	
	if ( fillMode == 0 || fillMode == 2 )
	{
		amount += players;
	}
	
	// use bots as balance
	if ( fillMode == 4 || fillMode == 5 )
	{
		diffPlayers = abs( alliesplayers - axisplayers );
		amount = fillAmount - ( diffPlayers - bots );
		
		if ( players + diffPlayers < fillAmount )
		{
			amount = players + bots;
		}
	}
	
	if ( players <= 0 && getdvarint( "bots_manage_fill_watchplayers" ) )
	{
		amount = fillAmount + bots;
	}
	
	if ( amount < fillAmount )
	{
		setdvar( "bots_manage_add", fillAmount - amount );
	}
	else if ( amount > fillAmount && getdvarint( "bots_manage_fill_kick" ) )
	{
		botsToKick = amount - fillAmount;
		
		if ( botsToKick > 64 )
		{
			botsToKick = 64;
		}
		
		for ( i = 0; i < botsToKick; i++ )
		{
			tempBot = getBotToKick();
			
			if ( isdefined( tempBot ) )
			{
				kick( tempBot getentitynumber(), "EXE_PLAYERKICKED" );
				
				wait 0.25;
			}
		}
	}
}

/*
	A server thread for monitoring all bot's in game. Will add and kick bots according to server settings.
*/
addBots()
{
	level endon( "game_ended" );
	
	bot_wait_for_host();
	
	for ( ;; )
	{
		wait 1.5;
		
		addBots_loop();
	}
}

/*
	A thread for ALL players, will monitor and grenades thrown.
*/
onGrenadeFire()
{
	self endon( "disconnect" );
	
	for ( ;; )
	{
		self waittill ( "grenade_fire", grenade, weaponName );
		
		if ( !isdefined( grenade ) )
		{
			continue;
		}
		
		grenade.name = weaponName;
		
		if ( weaponName == "smoke_grenade_mp" )
		{
			grenade thread AddToSmokeList();
		}
		else if ( issubstr( weaponName, "frag_" ) )
		{
			grenade thread AddToFragList( self );
		}
	}
}

/*
	Adds a frag grenade to the list of all frags
*/
AddToFragList( who )
{
	grenade = spawnstruct();
	grenade.origin = self getorigin();
	grenade.velocity = ( 0, 0, 0 );
	grenade.grenade = self;
	grenade.owner = who;
	grenade.team = who.team;
	grenade.throwback = undefined;
	
	grenade thread thinkFrag();
	
	level.bots_fraglist ListAdd( grenade );
}

/*
	Watches while the frag exists
*/
thinkFrag()
{
	while ( isdefined( self.grenade ) )
	{
		nowOrigin = self.grenade getorigin();
		self.velocity = ( nowOrigin - self.origin ) * 20;
		self.origin = nowOrigin;
		
		wait 0.05;
	}
	
	level.bots_fraglist ListRemove( self );
}

/*
	Adds a smoke grenade to the list of smokes in the game. Used to prevent bots from seeing through smoke.
*/
AddToSmokeList()
{
	grenade = spawnstruct();
	grenade.origin = self getorigin();
	grenade.state = "moving";
	grenade.grenade = self;
	
	grenade thread thinkSmoke();
	
	level.bots_smokelist ListAdd( grenade );
}

/*
	The smoke grenade logic.
*/
thinkSmoke()
{
	while ( isdefined( self.grenade ) )
	{
		self.origin = self.grenade getorigin();
		self.state = "moving";
		wait 0.05;
	}
	
	self.state = "smoking";
	wait 11.5;
	
	level.bots_smokelist ListRemove( self );
}

/*
	A thread for ALL players when they fire.
*/
onWeaponFired()
{
	self endon( "disconnect" );
	self.bots_firing = false;
	
	for ( ;; )
	{
		self waittill( "weapon_fired" );
		if ( self phase12Fair() || self phase12Awareness() )
		{
			if ( !issubstr( self getcurrentweapon(), "_silencer" ) )
			{
				self.bw_radar_shot_time = gettime();
				self.bw_radar_shot_pos = self.origin;
			}
		}
		if ( getdvarint( "bots_combat_hearing" ) )
		{
			self.bots_sound_time = gettime();
			self.bots_sound_pos = self.origin;
		}
		self thread doFiringThread();
	}
}

/*
	Lets bot's know that the player is firing.
*/
doFiringThread()
{
	self endon( "disconnect" );
	self endon( "weapon_fired" );
	self.bots_firing = true;
	wait 1;
	self.bots_firing = false;
}

/*
	When a player chats
*/
onPlayerChat()
{
	for ( ;; )
	{
		level waittill( "say", message, player, is_hidden );
		
		for ( i = 0; i < level.bots.size; i++ )
		{
			bot = level.bots[ i ];
			
			bot BotNotifyBotEvent( "chat", "chat", message, player, is_hidden );
		}
	}
}

/*
	Monitors turret usage
*/
turret_monitoruse_watcher()
{
	self endon( "death" );
	
	for ( ;; )
	{
		self waittill ( "trigger", player );
		
		self monitor_player_turret( player );
		
		self.owner = undefined;
		
		if ( isdefined( player ) )
		{
			player.turret = undefined;
		}
	}
}

/*
	While player uses turret
*/
monitor_player_turret( player )
{
	player endon( "death" );
	player endon( "disconnect" );
	
	player.turret = self;
	self.owner = player;
	
	self waittill( "turret_deactivate" );
}

/*
	Opt-in human gameplay samples. No persistent player identifiers are logged.
*/
telemetryLoop()
{
	level.bw_telemetry_next_id = 0;
	level.bw_telemetry_active = false;
	level.bw_telemetry_version = 2;
	level.bw_baseline_active = false;
	level.bw_baseline_next = 0;
	level.bw_trace_id = 0;

	for ( ;; )
	{
		if ( !getdvarint( "bots_telemetry" ) )
		{
			level.bw_telemetry_active = false;
			level.bw_baseline_active = false;
			level.bw_trace_id = 0;
			wait 1;
			continue;
		}

		version = 2;
		if ( getdvarint( "bots_telemetry_extended" ) )
			version = 3;
		if ( !level.bw_telemetry_active || level.bw_telemetry_version != version )
		{
			level.bw_telemetry_active = true;
			level.bw_telemetry_version = version;
			BotBuiltinPrintConsole( "BWTELEMETRY|" + version + "|start|" + getdvar( "mapname" ) + "|" + getdvar( "g_gametype" ) );
		}

		interval = getdvarint( "bots_telemetry_ms" );
		minimum = 500;
		if ( version == 3 )
			minimum = 200;
		if ( interval < minimum )
			interval = minimum;
		if ( interval > 5000 )
			interval = 5000;

		baseline = getdvarint( "bots_telemetry_baseline" );
		if ( baseline && ( getdvarint( "bots_learned_policy" ) || getdvarint( "bots_learned_routes" ) || getdvarint( "bots_learned_combat" ) ) )
			baseline = 2;
		if ( baseline && baseline != level.bw_baseline_active )
		{
			marker = "BWBASELINE|";
			if ( baseline == 2 )
				marker = "BWLEARNED|";
			BotBuiltinPrintConsole( marker + "3|start|" + getdvar( "mapname" ) + "|" + getdvar( "g_gametype" ) );
			level.bw_baseline_next = 0;
		}
		level.bw_baseline_active = baseline;
		level.bw_trace_id = 0;
		if ( baseline )
			level.bw_trace_id = getdvarint( "bots_trace_id" );
		baselineDue = baseline && gettime() >= level.bw_baseline_next;
		if ( baselineDue )
			level.bw_baseline_next = gettime() + 1000;

		for ( i = 0; i < level.players.size; i++ )
		{
			player = level.players[ i ];
			if ( !isdefined( player ) || !isdefined( player.pers ) )
				continue;
			if ( !isdefined( player.sessionstate ) || player.sessionstate != "playing" || !isreallyalive( player ) )
				continue;

			if ( player is_bot() )
			{
				if ( baselineDue )
					player telemetrySample( baseline );
			}
			else
				player telemetrySample( false );
		}

		wait interval / 1000.0;
	}
}

telemetrySample( baseline )
{
	if ( !isdefined( self.bw_telemetry_id ) )
	{
		level.bw_telemetry_next_id++;
		self.bw_telemetry_id = level.bw_telemetry_next_id;
	}

	pos = self.origin;
	vel = self getvelocity();
	weap = self getcurrentweapon();
	class = "none";
	if ( isdefined( weap ) && weap != "none" )
		class = weaponclass( weap );
	if ( !isdefined( class ) )
		class = "unknown";

	firing = 0;
	if ( isdefined( self.bots_firing ) && self.bots_firing )
		firing = 1;

	stance = self getstance();
	life = 0;
	if ( isdefined( self.bw_telemetry_life ) )
		life = self.bw_telemetry_life;
	ads = int( self playerads() * 100 );
	ground = 0;
	if ( self isonground() )
		ground = 1;
	marker = "BWTELEMETRY|";
	version = level.bw_telemetry_version;
	if ( baseline )
	{
		marker = "BWBASELINE|";
		if ( baseline == 2 )
			marker = "BWLEARNED|";
		version = 3;
	}
	record = marker + version + "|sample|" + gettime() + "|" + self.bw_telemetry_id + "|" + int( pos[ 0 ] ) + "|" + int( pos[ 1 ] ) + "|" + int( pos[ 2 ] ) + "|" + int( vel[ 0 ] ) + "|" + int( vel[ 1 ] ) + "|" + int( vel[ 2 ] ) + "|" + stance + "|" + class + "|" + firing + "|" + life + "|" + ads + "|" + ground + "|" + self.health;
	if ( version == 3 )
	{
		angles = self getplayerangles();
		attack = 0;
		if ( self attackbuttonpressed() )
			attack = 1;
		if ( !isdefined( weap ) )
			weap = "none";
		record += "|" + int( angles[ 0 ] * 100 ) + "|" + int( angles[ 1 ] * 100 ) + "|" + attack + "|" + weap;
	}
	if ( baseline )
	{
		profile = -1;
		skill = -1;
		if ( isdefined( self.bot_pers ) )
		{
			if ( isdefined( self.bot_pers.personality ) )
				profile = self.bot_pers.personality;
			if ( isdefined( self.bot_pers.skill ) && isdefined( self.bot_pers.skill.base ) )
				skill = self.bot_pers.skill.base;
		}
		record += "|" + profile + "|" + skill;
	}
	BotBuiltinPrintConsole( record );
	if ( baseline && level.bw_trace_id == self.bw_telemetry_id )
		self phase13TraceSample();
	if ( !baseline && getdvarint( "bots_telemetry_context" ) )
	{
		if ( !isdefined( self.bw_context_next ) || gettime() >= self.bw_context_next )
		{
			self.bw_context_next = gettime() + 1000;
			self phase12ContextSample();
		}
	}
}

telemetryLifeWatcher()
{
	self endon( "disconnect" );
	self.bw_telemetry_life = 0;
	for ( ;; )
	{
		self waittill( "spawned_player" );
		self.bw_telemetry_life++;
		self.bw_life_streak = 0;
		self.bw_radar_shot_time = undefined;
		self.bw_radar_shot_pos = undefined;
	}
}

/* Presets affect optional tactical work only. */
performanceTacticalLimit()
{
	limit = getdvarint( "bots_perf_tactical_budget" );
	preset = getdvarint( "bots_perf_preset" );
	if ( preset == 1 && limit > 6 )
		return 6;
	if ( preset == 3 && limit == 12 )
		return 24;
	return limit;
}

performanceCandidateLimit()
{
	if ( getdvarint( "bots_perf_preset" ) == 1 )
		return 4;
	return 8;
}

/* Shared fixed-window budgets. No waits or queued work in callback paths. */
performancePermit( kind, limit )
{
	if ( !isdefined( level.bw_perf_window ) )
		level.bw_perf_window = [];
	if ( !isdefined( level.bw_perf_used ) )
		level.bw_perf_used = [];
	if ( !isdefined( level.bw_perf_dropped ) )
		level.bw_perf_dropped = [];
	if ( !isdefined( level.bw_perf_total ) )
		level.bw_perf_total = [];
	now = gettime();
	if ( !isdefined( level.bw_perf_window[ kind ] ) || now - level.bw_perf_window[ kind ] >= 1000 )
	{
		level.bw_perf_window[ kind ] = now;
		level.bw_perf_used[ kind ] = 0;
	}
	if ( !isdefined( level.bw_perf_total[ kind ] ) )
		level.bw_perf_total[ kind ] = 0;
	if ( !isdefined( level.bw_perf_dropped[ kind ] ) )
		level.bw_perf_dropped[ kind ] = 0;
	if ( limit > 0 && level.bw_perf_used[ kind ] >= limit )
	{
		level.bw_perf_dropped[ kind ]++;
		return false;
	}
	level.bw_perf_used[ kind ]++;
	level.bw_perf_total[ kind ]++;
	return true;
}

performanceReportLoop()
{
	for ( ;; )
	{
		wait 60;
		BotPolicyReport();
		BotDiagSummaryReport();
		if ( isdefined( level.bw_perf_astar_count ) )
		{
			if ( getdvarint( "bots_perf_diag" ) )
				BotBuiltinPrintConsole( "BWPERF|astar|calls=" + level.bw_perf_astar_count + "|empty=" + level.bw_perf_astar_empty + "|nodes=" + level.bw_perf_astar_nodes + "|max_nodes=" + level.bw_perf_astar_max );
			level.bw_perf_astar_count = 0;
			level.bw_perf_astar_empty = 0;
			level.bw_perf_astar_nodes = 0;
			level.bw_perf_astar_max = 0;
		}
		if ( !isdefined( level.bw_perf_total ) )
			continue;
		kinds = getarraykeys( level.bw_perf_total );
		for ( i = 0; i < kinds.size; i++ )
		{
			kind = kinds[ i ];
			if ( getdvarint( "bots_perf_diag" ) )
				BotBuiltinPrintConsole( "BWPERF|" + kind + "|allowed=" + level.bw_perf_total[ kind ] + "|dropped=" + level.bw_perf_dropped[ kind ] );
			level.bw_perf_total[ kind ] = 0;
			level.bw_perf_dropped[ kind ] = 0;
		}
	}
}

telemetryCombatEvent( attacker, damage, kind )
{
	if ( !isdefined( level.bw_telemetry_active ) || !level.bw_telemetry_active || damage <= 0 )
		return;
	if ( !isdefined( attacker ) || !isplayer( attacker ) || attacker == self )
		return;
	if ( self is_bot() || attacker is_bot() )
		return;
	if ( !isdefined( self.bw_telemetry_id ) || !isdefined( attacker.bw_telemetry_id ) )
		return;
	limit = getdvarint( "bots_telemetry_event_limit" );
	if ( limit < 1 )
		limit = 1;
	if ( limit > 64 )
		limit = 64;
	if ( !performancePermit( "events", limit ) )
		return;
	BotBuiltinPrintConsole( "BWEVENT|1|" + getdvar( "mapname" ) + "|" + getdvar( "g_gametype" ) + "|" + gettime() + "|" + kind + "|" + attacker.bw_telemetry_id + "|" + self.bw_telemetry_id + "|" + damage + "|" + int( distance( attacker.origin, self.origin ) ) );
}
