/*
	_bot_internal
	Author: INeedGames
	Date: 09/26/2020
	The interal workings of the bots.
	Bots will do the basics, aim, move.
*/

#include common_scripts\utility;
#include maps\mp\_utility;
#include maps\mp\gametypes\_hud_util;
#include maps\mp\bots\_bot_utility;

/*
	When a bot is added (once ever) to the game (before connected).
	We init all the persistent variables here.
*/
added()
{
	self endon( "disconnect" );
	
	self.pers[ "bots" ] = [];
	
	self.pers[ "bots" ][ "skill" ] = [];
	self.pers[ "bots" ][ "skill" ][ "base" ] = 7; // a base knownledge of the bot
	self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.05; // how long it takes for a bot to aim to a location
	self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 0; // the reaction time of the bot for inital targets
	self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 0; // reaction time for the bots of reoccuring targets
	self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 2500; // how long a bot ads's when they cant see the target
	self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 10000; // how long a bot will look at a target's last position
	self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 25000; // how long a bot will remember a target before forgetting about it when they cant see the target
	self.pers[ "bots" ][ "skill" ][ "fov" ] = -1; // the fov of the bot, -1 being 360, 1 being 0
	self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 100000 * 2; // the longest distance a bot will target
	self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 100000; // the start distance before bot's target abilitys diminish
	self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0; // how long a bot waits after spawning before targeting, etc
	self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 10000; // how far a bot has awareness
	self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.05; // how fast a bot shoots semiauto
	self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 1; // how long a bot shoots after target dies/cant be seen
	self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 1; // how long a bot correct's their aim after targeting
	self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 1; // how far a bot's incorrect aim is
	self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 0.05; // how often a bot changes their bone target
	self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_head"; // a list of comma seperated bones the bot will aim at
	self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5; // a factor of how much ads to reduce when adsing
	self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5; // a factor of how much more aimspeed delay to add
	
	self.pers[ "bots" ][ "behavior" ] = [];
	self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 50; // percentage of how often the bot strafes a target
	self.pers[ "bots" ][ "behavior" ][ "nade" ] = 50; // percentage of how often the bot will grenade
	self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 50; // percentage of how often the bot will sprint
	self.pers[ "bots" ][ "behavior" ][ "camp" ] = 50; // percentage of how often the bot will camp
	self.pers[ "bots" ][ "behavior" ][ "follow" ] = 50; // percentage of how often the bot will follow
	self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 10; // percentage of how often the bot will crouch
	self.pers[ "bots" ][ "behavior" ][ "switch" ] = 1; // percentage of how often the bot will switch weapons
	self.pers[ "bots" ][ "behavior" ][ "class" ] = 1; // percentage of how often the bot will change classes
	self.pers[ "bots" ][ "behavior" ][ "jump" ] = 100; // percentage of how often the bot will jumpshot and dropshot
	
	self.pers[ "bots" ][ "behavior" ][ "quickscope" ] = false; // is a quickscoper
	self.pers[ "bots" ][ "behavior" ][ "initswitch" ] = 10; // percentage of how often the bot will switch weapons on spawn
	
	self.pers[ "bots" ][ "unlocks" ] = [];
}

/*
	When a bot connects to the game.
	This is called when a bot is added and when multiround gamemode starts.
*/
connected()
{
	self endon( "disconnect" );
	
	s = spawnstruct();
	s.skill = spawnstruct();
	s.behavior = spawnstruct();
	
	self.bot_pers = s;
	skill = s.skill;
	behavior = s.behavior;
	
	skill.base = self.pers[ "bots" ][ "skill" ][ "base" ];
	skill.aim_time = self.pers[ "bots" ][ "skill" ][ "aim_time" ];
	skill.init_react_time = self.pers[ "bots" ][ "skill" ][ "init_react_time" ];
	skill.reaction_time = self.pers[ "bots" ][ "skill" ][ "reaction_time" ];
	skill.no_trace_ads_time = self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ];
	skill.no_trace_look_time = self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ];
	skill.remember_time = self.pers[ "bots" ][ "skill" ][ "remember_time" ];
	skill.fov = self.pers[ "bots" ][ "skill" ][ "fov" ];
	skill.dist_max = self.pers[ "bots" ][ "skill" ][ "dist_max" ];
	skill.dist_start = self.pers[ "bots" ][ "skill" ][ "dist_start" ];
	skill.spawn_time = self.pers[ "bots" ][ "skill" ][ "spawn_time" ];
	skill.help_dist = self.pers[ "bots" ][ "skill" ][ "help_dist" ];
	skill.semi_time = self.pers[ "bots" ][ "skill" ][ "semi_time" ];
	skill.shoot_after_time = self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ];
	skill.aim_offset_time = self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ];
	skill.aim_offset_amount = self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ];
	skill.bone_update_interval = self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ];
	skill.bones = self.pers[ "bots" ][ "skill" ][ "bones" ];
	skill.ads_fov_multi = self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ];
	skill.ads_aimspeed_multi = self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ];
	
	behavior.strafe = self.pers[ "bots" ][ "behavior" ][ "strafe" ];
	behavior.nade = self.pers[ "bots" ][ "behavior" ][ "nade" ];
	behavior.sprint = self.pers[ "bots" ][ "behavior" ][ "sprint" ];
	behavior.camp = self.pers[ "bots" ][ "behavior" ][ "camp" ];
	behavior.follow = self.pers[ "bots" ][ "behavior" ][ "follow" ];
	behavior.crouch = self.pers[ "bots" ][ "behavior" ][ "crouch" ];
	behavior.switch_weapon = self.pers[ "bots" ][ "behavior" ][ "switch" ];
	behavior.class = self.pers[ "bots" ][ "behavior" ][ "class" ];
	behavior.jump = self.pers[ "bots" ][ "behavior" ][ "jump" ];
	
	behavior.quickscope = self.pers[ "bots" ][ "behavior" ][ "quickscope" ];
	behavior.initswitch = self.pers[ "bots" ][ "behavior" ][ "initswitch" ];
	
	s.personality = self.pers[ "bots" ][ "personality" ];
	if ( !isdefined( s.personality ) )
	{
		s.personality = randomint( 7 );
	}
	if ( getdvarint( "bots_personality_named" ) && isdefined( level.bw_named_personalities ) )
	{
		key = tolower( self.name );
		if ( isdefined( level.bw_named_personalities[ key ] ) )
			s.personality = level.bw_named_personalities[ key ];
	}
	if ( getdvarint( "bots_personality" ) && getdvarint( "bots_personality_diag" ) )
	{
		if ( getdvarint( "bots_diag_summary" ) )
		{
			profile = self personalityName();
			BotDiagCount( "personality_" + profile );
		}
		else
			BotBuiltinPrintConsole( "BWPERSONALITY|assigned|profile=" + self personalityName() + ";map=" + getdvar( "mapname" ) );
	}

	s.unlocks = self.pers[ "bots" ][ "unlocks" ];
	self.pers[ "bots" ] = undefined;
	
	self.bot = spawnstruct();
	self.bot.adaptive_deaths = [];
	self.bot.adaptive_cursor = 0;
	self.bot.adaptive_last_death = -30000;
	self.bot.adaptive_streak = 0;
	self.bot.adaptive_last_kill = -30000;
	
	self resetBotVars();
	
	self thread onPlayerSpawned();
	
	self thread applyPersOnGameEnd();
}

/*
	When the game ends, we save the bot_pers struct to the persistent dictionary.
*/
applyPersOnGameEnd()
{
	self endon( "disconnect" );
	
	level waittill( "game_ended" );
	
	bot_pers = self.bot_pers;
	skill = bot_pers.skill;
	behavior = bot_pers.behavior;
	
	self.pers[ "bots" ] = [];
	
	self.pers[ "bots" ][ "skill" ] = [];
	self.pers[ "bots" ][ "skill" ][ "base" ] = skill.base;
	self.pers[ "bots" ][ "skill" ][ "aim_time" ] = skill.aim_time;
	self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = skill.init_react_time;
	self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = skill.reaction_time;
	self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = skill.no_trace_ads_time;
	self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = skill.no_trace_look_time;
	self.pers[ "bots" ][ "skill" ][ "remember_time" ] = skill.remember_time;
	self.pers[ "bots" ][ "skill" ][ "fov" ] = skill.fov;
	self.pers[ "bots" ][ "skill" ][ "dist_max" ] = skill.dist_max;
	self.pers[ "bots" ][ "skill" ][ "dist_start" ] = skill.dist_start;
	self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = skill.spawn_time;
	self.pers[ "bots" ][ "skill" ][ "help_dist" ] = skill.help_dist;
	self.pers[ "bots" ][ "skill" ][ "semi_time" ] = skill.semi_time;
	self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = skill.shoot_after_time;
	self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = skill.aim_offset_time;
	self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = skill.aim_offset_amount;
	self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = skill.bone_update_interval;
	self.pers[ "bots" ][ "skill" ][ "bones" ] = skill.bones;
	self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = skill.ads_fov_multi;
	self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = skill.ads_aimspeed_multi;
	
	self.pers[ "bots" ][ "behavior" ] = [];
	self.pers[ "bots" ][ "behavior" ][ "strafe" ] = behavior.strafe;
	self.pers[ "bots" ][ "behavior" ][ "nade" ] = behavior.nade;
	self.pers[ "bots" ][ "behavior" ][ "sprint" ] = behavior.sprint;
	self.pers[ "bots" ][ "behavior" ][ "camp" ] = behavior.camp;
	self.pers[ "bots" ][ "behavior" ][ "follow" ] = behavior.follow;
	self.pers[ "bots" ][ "behavior" ][ "crouch" ] = behavior.crouch;
	self.pers[ "bots" ][ "behavior" ][ "switch" ] = behavior.switch_weapon;
	self.pers[ "bots" ][ "behavior" ][ "class" ] = behavior.class;
	self.pers[ "bots" ][ "behavior" ][ "jump" ] = behavior.jump;
	
	self.pers[ "bots" ][ "behavior" ][ "quickscope" ] = behavior.quickscope;
	self.pers[ "bots" ][ "behavior" ][ "initswitch" ] = behavior.initswitch;
	
	self.pers[ "bots" ][ "personality" ] = bot_pers.personality;
	self.pers[ "bots" ][ "unlocks" ] = bot_pers.unlocks;
}

/*
	The callback hook for when the bot gets killed.
*/
onKilled( eInflictor, eAttacker, iDamage, sMeansOfDeath, sWeapon, vDir, sHitLoc, timeOffset, deathAnimDuration )
{
	if ( ( !getdvarint( "bots_adaptive_tactics" ) && !getdvarint( "bots_adaptive_behavior" ) ) || !isdefined( self.bot ) || !isdefined( self.bot.adaptive_deaths ) )
		return;
	if ( !isdefined( eAttacker ) || !isplayer( eAttacker ) || eAttacker == self )
		return;
	if ( level.teambased && ( !isdefined( eAttacker.team ) || !isdefined( self.team ) || eAttacker.team == self.team ) )
		return;
	if ( gettime() - self.bot.adaptive_last_death > 30000 )
		self.bot.adaptive_streak = 0;
	if ( self.bot.adaptive_streak < 3 )
		self.bot.adaptive_streak++;
	self.bot.adaptive_last_death = gettime();
	entry = spawnstruct();
	entry.pos = self.origin;
	entry.time = gettime();
	self.bot.adaptive_deaths[ self.bot.adaptive_cursor ] = entry;
	self.bot.adaptive_cursor = ( self.bot.adaptive_cursor + 1 ) % 4;
}

/*
	Temporary personal death-location memory, retained across respawns.
*/
adaptiveDanger( pos, now )
{
	if ( !isdefined( self.bot.adaptive_deaths ) )
		return false;
	for ( j = 0; j < self.bot.adaptive_deaths.size; j++ )
	{
		entry = self.bot.adaptive_deaths[ j ];
		if ( now - entry.time < 30000 && distancesquared( pos, entry.pos ) < 128 * 128 )
			return true;
	}
	return false;
}

adaptiveRetreatHealth( base )
{
	if ( !getdvarint( "bots_adaptive_tactics" ) || !isdefined( self.bot.adaptive_streak ) || gettime() - self.bot.adaptive_last_death >= 30000 || self.bot.adaptive_streak < 2 )
		return base;
	if ( base >= 45 )
		return base;
	if ( base + 10 > 45 )
		return 45;
	return base + 10;
}

/*
	The callback hook when the bot gets damaged.
*/
onDamage( eInflictor, eAttacker, iDamage, iDFlags, sMeansOfDeath, sWeapon, vPoint, vDir, sHitLoc, timeOffset )
{
	if ( getdvarint( "bots_human_perception" ) && isdefined( self.bot ) && isdefined( eAttacker ) && isplayer( eAttacker ) && eAttacker != self && isdefined( vDir ) )
	{
		if ( ( !level.teambased || eAttacker.team != self.team ) && lengthsquared( vDir ) > 0.01 )
		{
			direction = vectornormalize( vDir );
			pos = self geteye() - direction * 512;
			pos += ( randomintrange( -96, 97 ), randomintrange( -96, 97 ), 0 );
			self humanNotice( pos, 2 );
		}
	}
	if ( getdvarint( "bots_combat_danger_memory" ) && iDamage >= 25 && isdefined( self.bot ) )
	{
		self.bot.combat_danger_pos = self.origin;
		self.bot.combat_danger_time = gettime();
	}
}

/*
	We clear all of the script variables and other stuff for the bots.
*/
resetBotVars()
{
	self.bot.human_notice_pos = undefined;
	self.bot.human_notice_until = 0;
	self.bot.human_notice_priority = 0;
	self.bot.human_target_since = 0;
	self.bot.phase12_attention_next = 0;
	self.bot.phase12_attention_roll = 0;
	self.bot.phase12_air_next = 0;
	self.bot.phase12_air_hold = 0;
	self.bot.script_target = undefined;
	self.bot.script_target_offset = undefined;
	self.bot.targets = [];
	self.bot.target = undefined;
	self.bot.target_this_frame = undefined;
	self.bot.jav_loc = undefined;
	self.bot.after_target = undefined;
	self.bot.after_target_pos = undefined;
	
	self.bot.script_aimpos = undefined;
	
	self.bot.script_goal = undefined;
	self.bot.script_goal_dist = 0.0;
	
	self.bot.next_wp = -1;
	self.bot.second_next_wp = -1;
	self.bot.towards_goal = undefined;
	self notify( "cleanup_astar" );
	self releaseAStar();
	self.bot.failed_edges = [];
	self.bot.failed_edge_cursor = 0;
	self.bot.walk_edge_from = -1;
	self.bot.moveto = self.origin;
	self.bot.stop_move = false;
	self.bot.greedy_path = false;
	self.bot.climbing = false;
	self.bot.wantsprint = false;
	self.bot.last_next_wp = -1;
	self.bot.last_second_next_wp = -1;
	
	self.bot.isfrozen = false;
	self.bot.sprintendtime = -1;
	self.bot.combat_reload_time = -5000;
	self.bot.combat_cover_time = -5000;
	self.bot.combat_flank_time = -6000;
	self.bot.combat_flank_last = undefined;
	self.bot.combat_recent_goals = [];
	self.bot.combat_recent_cursor = 0;
	self.bot.combat_timing_factor = randomintrange( 85, 116 );
	self.bot.combat_nade_time = -8000;
	self.bot.combat_retreat_time = -6000;
	self.bot.combat_hearing_time = -5000;
	self.bot.combat_sound_seen = -1;
	self.bot.combat_danger_pos = undefined;
	self.bot.combat_danger_time = -10000;
	self.bot.combat_spacing_time = -6000;
	self.bot.isreloading = false;
	self.bot.issprinting = false;
	self.bot.isfragging = false;
	self.bot.issmoking = false;
	self.bot.isfraggingafter = false;
	self.bot.issmokingafter = false;
	self.bot.isknifing = false;
	self.bot.isknifingafter = false;
	self.bot.knifing_target = undefined;
	
	self.bot.semi_time = false;
	self.bot.jump_time = undefined;
	self.bot.last_fire_time = -1;
	
	self.bot.is_cur_full_auto = false;
	self.bot.cur_weap_dist_multi = 1;
	self.bot.is_cur_sniper = false;
	self.bot.is_cur_akimbo = false;
	
	self.bot.prio_objective = false;
	
	self.bot.rand = randomint( 100 );
	
	self BotBuiltinBotStop();
}

/*
	When the bot spawns.
*/
onPlayerSpawned()
{
	self endon( "disconnect" );
	
	for ( ;; )
	{
		self waittill( "spawned_player" );
		
		self resetBotVars();
		self thread onWeaponChange();
		self thread onLastStand();
		
		self thread reload_watch();
		self thread sprint_watch();
		
		self thread watchUsingRemote();
		
		self thread spawned();
	}
}

/*
	Sets the factor of distance for a weapon
*/
SetWeaponDistMulti( weap )
{
	if ( weap == "none" )
	{
		return 1;
	}
	
	switch ( weaponclass( weap ) )
	{
		case "rifle":
			return 0.9;
			
		case "smg":
			return 0.7;
			
		case "pistol":
			return 0.5;
			
		default:
			return 1;
	}
}

/*
	Is the weap a sniper
*/
IsWeapSniper( weap )
{
	if ( weap == "none" )
	{
		return false;
	}
	
	if ( weaponclass( weap ) != "sniper" )
	{
		return false;
	}
	
	return true;
}

/*
	When the bot changes weapon.
*/
onWeaponChange()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	first = true;
	
	for ( ;; )
	{
		newWeapon = undefined;
		
		if ( first )
		{
			first = false;
			newWeapon = self getcurrentweapon();
		}
		else
		{
			self waittill( "weapon_change", newWeapon );
		}
		
		self.bot.is_cur_full_auto = WeaponIsFullAuto( newWeapon );
		self.bot.cur_weap_dist_multi = SetWeaponDistMulti( newWeapon );
		self.bot.is_cur_sniper = IsWeapSniper( newWeapon );
		self.bot.is_cur_akimbo = issubstr( newWeapon, "_akimbo_" );
	}
}

/*
	Update's the bot if it is reloading.
*/
reload_watch_loop()
{
	self.bot.isreloading = true;
	
	while ( true )
	{
		ret = self waittill_any_timeout( 7.5, "reload" );
		
		if ( ret == "timeout" )
		{
			break;
		}
		
		weap = self getcurrentweapon();
		
		if ( weap == "none" )
		{
			break;
		}
		
		if ( self getweaponammoclip( weap ) >= weaponclipsize( weap ) )
		{
			break;
		}
	}
	
	self.bot.isreloading = false;
}

/*
	Update's the bot if it is reloading.
*/
reload_watch()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	for ( ;; )
	{
		self waittill( "reload_start" );
		self reload_watch_loop();
	}
}

/*
	Updates the bot if it is sprinting.
*/
sprint_watch()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	for ( ;; )
	{
		self waittill( "sprint_begin" );
		self.bot.issprinting = true;
		self waittill( "sprint_end" );
		self.bot.issprinting = false;
		self.bot.sprintendtime = gettime();
	}
}

/*
	When the bot enters laststand, we fix the weapons
*/
onLastStand()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	while ( true )
	{
		while ( !self inLastStand() )
		{
			wait 0.05;
		}
		
		self notify( "kill_goal" );
		
		while ( self inLastStand() )
		{
			wait 0.05;
		}
	}
}

/*
	When the bot uses a remote killstreak
*/
watchUsingRemote()
{
	self endon( "disconnect" );
	self endon( "spawned_player" );
	
	for ( ;; )
	{
		wait 1;
		
		if ( !isalive( self ) )
		{
			return;
		}
		
		if ( !self isusingremote() )
		{
			continue;
		}
		
		if ( isdefined( level.chopper ) && isdefined( level.chopper.gunner ) && level.chopper.gunner == self )
		{
			self watchUsingMinigun();
		}
		
		if ( isdefined( level.ac130player ) && level.ac130player == self )
		{
			self thread watchAc130Weapon();
			self watchUsingAc130();
		}
		
		if ( isdefined( self.rocket ) )
		{
			self watchUsingPred();
			self BotBuiltinBotAction( "-remote" );
		}
		
		self.bot.targets = [];
		self notify( "kill_goal" );
	}
}

/*
	Returns the angle delta
*/
getRemoteAngleSpeed( len )
{
	furthest = 10.0;
	max_speed = 127;
	
	switch ( self.bot_pers.skill.base )
	{
		case 1:
			furthest = 5.0;
			max_speed = 20;
			break;
			
		case 2:
			furthest = 6.0;
			max_speed = 35;
			break;
			
		case 3:
			furthest = 7.0;
			max_speed = 55;
			break;
			
		case 4:
			furthest = 8.0;
			max_speed = 65;
			break;
			
		case 5:
			furthest = 9.0;
			max_speed = 75;
			break;
			
		case 6:
			furthest = 10.0;
			max_speed = 100;
			break;
			
		case 7:
			furthest = 15.0;
			max_speed = 127;
			break;
	}
	
	if ( len >= furthest )
	{
		return max_speed;
	}
	
	if ( len <= 0.0 )
	{
		return 0;
	}
	
	return Round( ( len / furthest ) * max_speed );
}

/*
	time to boost the rocket
*/
getRemoteBoostTime()
{
	switch ( self.bot_pers.skill.base )
	{
		case 1:
			return 99999;
			
		case 2:
			return 15000;
			
		case 3:
			return 10000;
			
		case 4:
			return 5000;
			
		case 5:
			return 2500;
			
		case 6:
			return 1000;
			
		case 7:
			return 500;
			
		default:
			return 500;
	}
}

/*
	While in rocket
*/
watchUsingPred()
{
	self.rocket endon( "death" );
	
	self BotBuiltinBotRemoteAngles( 0, 0 );
	self BotBuiltinBotAction( "+remote" );
	
	pressedFire = false;
	sTime = gettime();
	
	while ( isdefined( self.rocket ) )
	{
		self.bot.targets = []; // dont want to fire from aim thread
		// because geteye doesnt return the eye of the missile
		
		target = undefined;
		myeye = self.rocket.origin;
		myangles = self.rocket.angles;
		bestfov = 0.0;
		
		for ( i = level.players.size - 1; i >= 0; i-- )
		{
			player = level.players[ i ];
			
			if ( !isdefined( player ) || !isdefined( player.team ) )
			{
				continue;
			}
			
			if ( player == self || ( level.teambased && player.team == self.team ) )
			{
				continue;
			}
			
			if ( player.sessionstate != "playing" || !isreallyalive( player ) )
			{
				continue;
			}
			
			if ( player _hasperk( "specialty_coldblooded" ) )
			{
				continue;
			}
			
			if ( !bullettracepassed( myeye, player.origin + ( 0, 0, 25 ), false, self.rocket ) )
			{
				continue;
			}
			
			thisfov = getConeDot( player.origin, myeye, myangles );
			
			if ( thisfov < 0.75 )
			{
				continue;
			}
			
			if ( isdefined( target ) && thisfov < bestfov )
			{
				continue;
			}
			
			target = player;
			bestfov = thisfov;
		}
		
		if ( isdefined( target ) )
		{
			if ( !pressedFire && gettime() - sTime > self getRemoteBoostTime() )
			{
				pressedFire = true;
				self thread pressFire();
			}
			
			if ( bestfov < 0.999995 && distancesquared( target.origin, myeye ) > 256 * 256 )
			{
				angles = vectortoangles( ( target.origin - myeye ) - anglestoforward( myangles ) );
				angles -= myangles;
				angles = ( angleclamp180( angles[ 0 ] ), angleclamp180( angles[ 1 ] ), 0 );
				angles = vectornormalize( angles ) * self getRemoteAngleSpeed( length( angles ) );
				
				self BotBuiltinBotRemoteAngles( int( angles[ 0 ] ), int( angles[ 1 ] ) );
			}
			else
			{
				self BotBuiltinBotRemoteAngles( 0, 0 );
			}
		}
		else
		{
			self BotBuiltinBotRemoteAngles( 0, 0 );
		}
		
		wait 0.05;
	}
}

/*
	WHen it uses the helicopter minigun
*/
watchUsingMinigun()
{
	self endon( "heliPlayer_removed" );
	
	while ( isdefined( level.chopper ) && isdefined( level.chopper.gunner ) && level.chopper.gunner == self )
	{
		if ( self getcurrentweapon() != "heli_remote_mp" )
		{
			self switchtoweapon( "heli_remote_mp" );
		}
		
		if ( isdefined( self.bot.target ) && ( !self phase12Fair() || ( isdefined( self.bot.target.entity ) && self.bot.target.trace_time && !self.bot.target.no_trace_time ) ) )
		{
			self thread pressFire();
		}
		
		wait 0.05;
	}
}

/*
	When it uses the ac130
*/
watchAc130Weapon()
{
	self endon( "ac130player_removed" );
	self endon( "disconnect" );
	self endon( "spawned_player" );
	
	while ( isdefined( level.ac130player ) && level.ac130player == self )
	{
		curWeap = self getcurrentweapon();
		
		if ( curWeap != "ac130_105mm_mp" && curWeap != "ac130_40mm_mp" && curWeap != "ac130_25mm_mp" )
		{
			self switchtoweapon( "ac130_105mm_mp" );
		}
		
		if ( isdefined( self.bot.target ) && ( !self phase12Fair() || ( isdefined( self.bot.target.entity ) && self.bot.target.trace_time && !self.bot.target.no_trace_time ) ) )
		{
			self thread pressFire();
		}
		
		wait 0.05;
	}
}

/*
	Swap between the ac130 weapons while in it
*/
watchUsingAc130()
{
	self endon( "ac130player_removed" );
	
	while ( isdefined( level.ac130player ) && level.ac130player == self )
	{
		self switchtoweapon( "ac130_105mm_mp" );
		wait 1 + randomint( 2 );
		self switchtoweapon( "ac130_40mm_mp" );
		wait 2 + randomint( 2 );
		self switchtoweapon( "ac130_25mm_mp" );
		wait 3 + randomint( 2 );
	}
}

/*
	We wait for a time defined by the bot's difficulty and start all threads that control the bot.
*/
spawned()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	wait self.bot_pers.skill.spawn_time;
	
	self thread doBotMovement();
	
	self thread grenade_danager();
	self thread target();
	self thread updateBones();
	self thread aim();
	self thread check_reload();
	self thread stance();
	self thread onNewEnemy();
	self thread walk();
	if ( getdvarint( "bots_air_shelter" ) )
		self thread phase12AirInterrupt();
	self thread watchHoldBreath();
	self thread watchGrenadeFire();
	self thread watchPickupGun();
	
	self notify( "bot_spawned" );
}

/*
	watchPickupGun
*/
watchPickupGun()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	for ( ;; )
	{
		wait 1;
		
		if ( self usebuttonpressed() )
		{
			continue;
		}
		
		// todo have bots use turrets instead of just kicking them off of it
		if ( isdefined( self.turret ) )
		{
			self thread use( 0.5 );
			continue;
		}
		
		weap = self getcurrentweapon();
		
		if ( weap != "none" && self getammocount( weap ) )
		{
			continue;
		}
		
		self thread use( 0.5 );
	}
}

/*
	Watches when the bot fires a grenade
*/
watchGrenadeFire()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	for ( ;; )
	{
		self waittill( "grenade_fire", nade, weapname );
		
		if ( !isdefined( nade ) )
		{
			continue;
		}
		
		if ( weapname == "c4_mp" )
		{
			self thread watchC4Thrown( nade );
		}
	}
}

/*
	Watches the c4
*/
watchC4Thrown( c4 )
{
	self endon( "disconnect" );
	c4 endon( "death" );
	
	wait 0.5;
	
	for ( ;; )
	{
		wait 1 + randomint( 50 ) * 0.05;
		
		shouldBreak = false;
		
		for ( i = 0; i < level.players.size; i++ )
		{
			player = level.players[ i ];
			
			if ( player == self )
			{
				continue;
			}
			
			if ( ( level.teambased && self.team == player.team ) || player.sessionstate != "playing" || !isreallyalive( player ) )
			{
				continue;
			}
			
			if ( self phase12Fair() && ( !isreallyalive( self ) || !isdefined( self.bot.target ) || self.bot.target.entity != player || !self.bot.target.trace_time || !self phase12PlayerVisible( player ) ) )
				continue;
			if ( distancesquared( c4.origin, player.origin ) > 200 * 200 )
			{
				continue;
			}
			
			if ( !bullettracepassed( c4.origin, player.origin + ( 0, 0, 25 ), false, c4 ) )
			{
				continue;
			}
			
			shouldBreak = true;
		}
		
		if ( shouldBreak )
		{
			break;
		}
	}
	
	if ( self getcurrentweapon() != "c4_mp" )
	{
		self notify( "alt_detonate" );
	}
	else
	{
		self thread pressFire();
	}
}

/*
	Bot moves towards the point
*/
doBotMovement_loop( data )
{
	move_To = self.bot.moveto;
	angles = self getplayerangles();
	dir = ( 0, 0, 0 );
	
	if ( distancesquared( self.origin, move_To ) >= 49 )
	{
		cosa = cos( 0 - angles[ 1 ] );
		sina = sin( 0 - angles[ 1 ] );
		
		// get the direction
		dir = move_To - self.origin;
		
		// rotate our direction according to our angles
		dir = ( dir[ 0 ] * cosa - dir[ 1 ] * sina,
				dir[ 0 ] * sina + dir[ 1 ] * cosa,
				0 );
				
		// make the length 127
		dir = vectornormalize( dir ) * 127;
		
		// invert the second component as the engine requires this
		dir = ( dir[ 0 ], 0 - dir[ 1 ], 0 );
	}
	
	// climb through windows
	if ( self ismantling() )
	{
		data.wasmantling = true;
		self crouch();
	}
	else if ( data.wasmantling )
	{
		data.wasmantling = false;
		self stand();
	}
	
	startPos = self.origin + ( 0, 0, 50 );
	startPosForward = startPos + anglestoforward( ( 0, angles[ 1 ], 0 ) ) * 25;
	bt = bullettrace( startPos, startPosForward, false, self );
	
	if ( bt[ "fraction" ] >= 1 )
	{
		// check if need to jump
		bt = bullettrace( startPosForward, startPosForward - ( 0, 0, 40 ), false, self );
		
		if ( bt[ "fraction" ] < 1 && bt[ "normal" ][ 2 ] > 0.9 && data.i > 1.5 && !self isonladder() )
		{
			data.i = 0;
			self thread jump();
		}
	}
	// check if need to knife glass
	else if ( bt[ "surfacetype" ] == "glass" )
	{
		if ( data.i > 1.5 )
		{
			data.i = 0;
			self thread knife();
		}
	}
	else
	{
		// check if need to crouch
		if ( bullettracepassed( startPos - ( 0, 0, 25 ), startPosForward - ( 0, 0, 25 ), false, self ) && !self.bot.climbing )
		{
			self crouch();
		}
	}
	
	// move!
	if ( ( self.bot.wantsprint && self.bot.issprinting ) || isdefined( self.bot.knifing_target ) )
	{
		dir = ( 127, dir[ 1 ], 0 );
	}
	
	self BotBuiltinBotMovement( int( dir[ 0 ] ), int( dir[ 1 ] ) );
}

/*
	Bot moves towards the point
*/
doBotMovement()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	data = spawnstruct();
	data.wasmantling = false;
	
	for ( data.i = 0; true; data.i += 0.05 )
	{
		wait 0.05;
		
		waittillframeend;
		self doBotMovement_loop( data );
	}
}

/*
	The hold breath thread.
*/
watchHoldBreath()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	for ( ;; )
	{
		wait 1;
		
		if ( self.bot.isfrozen )
		{
			continue;
		}
		
		self holdbreath( self playerads() > 0 );
	}
}

/*
	Throws back frag grenades
*/
grenade_danager_loop()
{
	myEye = self geteye();
	
	for ( i = level.bots_fraglist.count - 1; i >= 0; i-- )
	{
		frag = level.bots_fraglist.data[ i ];
		
		if ( level.teambased && frag.team == self.team )
		{
			continue;
		}
		
		if ( lengthsquared( frag.velocity ) > 10000 )
		{
			continue;
		}
		
		if ( distancesquared( self.origin, frag.origin ) > 20000 )
		{
			continue;
		}
		
		if ( !bullettracepassed( myEye, frag.origin, false, frag.grenade ) )
		{
			continue;
		}
		
		self BotNotifyBotEvent( "throwback", "stop", frag );
		self thread frag();
		break;
	}
}

/*
	Throws back frag grenades
*/
grenade_danager()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	for ( ;; )
	{
		wait 1;
		
		if ( self inLastStand() && !self _hasperk( "specialty_laststandoffhand" ) && !self inFinalStand() )
		{
			continue;
		}
		
		if ( self.bot.isfrozen || level.gameended || !gameflag( "prematch_done" ) )
		{
			continue;
		}
		
		if ( self.bot.isfraggingafter || self.bot.issmokingafter || self isusingremote() )
		{
			continue;
		}
		
		if ( self isDefusing() || self isPlanting() )
		{
			continue;
		}
		
		if ( !getdvarint( "bots_play_nade" ) )
		{
			continue;
		}
		
		self grenade_danager_loop();
	}
}

/*
	Bots will update its needed stance according to the nodes on the level. Will also allow the bot to sprint when it can.
*/
stance_loop()
{
	toStance = "stand";
	
	if ( self.bot.next_wp != -1 )
	{
		toStance = level.waypoints[ self.bot.next_wp ].type;
	}
	
	if ( !isdefined( toStance ) )
	{
		toStance = "crouch";
	}
	
	if ( toStance == "stand" && randomint( 100 ) <= ( self learnedCrouchChance( self personalityChance( "crouch", self.bot_pers.behavior.crouch ) ) ) )
	{
		toStance = "crouch";
	}
	
	if ( self.hasriotshieldequipped && isdefined( self.bot.target ) && isdefined( self.bot.target.entity ) && isplayer( self.bot.target.entity ) )
	{
		toStance = "crouch";
	}
	
	if ( toStance == "climb" )
	{
		self.bot.climbing = true;
		toStance = "stand";
	}
	
	if ( toStance != "stand" && toStance != "crouch" && toStance != "prone" )
	{
		toStance = "crouch";
	}
	
	if ( toStance == "stand" )
	{
		self stand();
	}
	else if ( toStance == "crouch" )
	{
		self crouch();
	}
	else
	{
		self prone();
	}
	
	chance = self policyBlend( 1, self personalityChance( "sprint", self.bot_pers.behavior.sprint ) );
	
	if ( gettime() - self.lastspawntime < 5000 )
	{
		chance *= 2;
	}
	
	if ( isdefined( self.bot.script_goal ) && distancesquared( self.origin, self.bot.script_goal ) > 256 * 256 )
	{
		chance *= 2;
	}
	
	if ( toStance != "stand" || self.bot.isreloading || self.bot.issprinting || self.bot.isfraggingafter || self.bot.issmokingafter )
	{
		return;
	}
	
	if ( randomint( 100 ) > chance )
	{
		return;
	}
	
	if ( isdefined( self.bot.target ) && self canFire( self getcurrentweapon() ) && self isInRange( self.bot.target.dist, self getcurrentweapon() ) )
	{
		return;
	}
	
	if ( self.bot.sprintendtime != -1 && gettime() - self.bot.sprintendtime < 2000 )
	{
		return;
	}
	
	if ( !isdefined( self.bot.towards_goal ) || distancesquared( self.origin, physicstrace( self geteye(), self geteye() + anglestoforward( self getplayerangles() ) * 1024, false, undefined ) ) < level.bots_minsprintdistance || getConeDot( self.bot.towards_goal, self.origin, self getplayerangles() ) < 0.75 )
	{
		return;
	}
	
	self thread sprint();
	self thread setBotWantSprint();
}

/*
	Stops the sprint fix when goal is completed
*/
setBotWantSprint()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	self notify( "setBotWantSprint" );
	self endon( "setBotWantSprint" );
	
	self.bot.wantsprint = true;
	
	self waittill_notify_or_timeout( "kill_goal", 10 );
	
	self.bot.wantsprint = false;
}

/*
	Bots will update its needed stance according to the nodes on the level. Will also allow the bot to sprint when it can.
*/
stance()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	for ( ;; )
	{
		self waittill_either( "finished_static_waypoints", "new_static_waypoint" );
		
		self.bot.climbing = false;
		
		if ( self.bot.isfrozen || self isusingremote() )
		{
			continue;
		}
		
		self stance_loop();
	}
}

/*
	Bot will wait until firing.
*/
check_reload()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	for ( ;; )
	{
		self waittill_notify_or_timeout( "weapon_fired", 5 );
		self thread reload_thread();
	}
}

/*
	Bot will reload after firing if needed.
*/
reload_thread()
{
	self endon( "disconnect" );
	self endon( "death" );
	self endon( "weapon_fired" );
	
	wait 2.5;
	
	if ( self.bot.isfrozen || level.gameended || !gameflag( "prematch_done" ) )
	{
		return;
	}
	
	if ( self.bot.isreloading || self.bot.isfraggingafter || self.bot.issmokingafter || self.bot.isfrozen )
	{
		return;
	}
	
	cur = self getcurrentweapon();
	
	if ( cur == "" || cur == "none" )
	{
		return;
	}
	
	if ( isweaponcliponly( cur ) || !self getweaponammostock( cur ) || self isusingremote() )
	{
		return;
	}
	
	maxsize = weaponclipsize( cur );
	cursize = self getweaponammoclip( cur );
	
	if ( maxsize <= 0 )
	{
		return;
	}
	
	if ( isdefined( self.bot.target ) )
	{
		if ( !getdvarint( "bots_combat_reload" ) || self.bot.target.no_trace_time < 1500 || cursize * 4 > maxsize )
		{
			return;
		}
		
		if ( gettime() - self.bot.combat_reload_time < 3000 || self.bot.prio_objective )
		{
			return;
		}
	}
	
	if ( cursize * 2 < maxsize )
	{
		self.bot.combat_reload_time = gettime();
		self thread reload();
	}
}

/*
	Updates the bot's target bone
*/
updateBones()
{
	self endon( "disconnect" );
	self endon( "spawned_player" );
	
	for ( ;; )
	{
		oldbones = self.bot_pers.skill.bones;
		bones = strtok( oldbones, "," );
		
		while ( oldbones == self.bot_pers.skill.bones )
		{
			self waittill_any_timeout( self.bot_pers.skill.bone_update_interval, "new_enemy" );
			
			if ( !isalive( self ) )
			{
				return;
			}
			
			if ( !isdefined( self.bot.target ) )
			{
				continue;
			}
			
			self.bot.target.bone = random( bones );
		}
	}
}

/*
	Creates the base target obj
*/
createTargetObj( ent, theTime )
{
	obj = spawnstruct();
	obj.entity = ent;
	obj.last_seen_pos = ( 0, 0, 0 );
	obj.dist = 0;
	obj.time = theTime;
	obj.trace_time = 0;
	obj.no_trace_time = 0;
	obj.trace_time_time = 0;
	obj.combat_observed = false;
	obj.rand = randomint( 100 );
	obj.human_visible_ms = 0;
	obj.human_react = 0;
	if ( getdvarint( "bots_human_perception" ) )
		obj.human_react = randomintrange( 0, 151 );
	obj.didlook = false;
	obj.offset = undefined;
	obj.bone = undefined;
	obj.aim_offset = undefined;
	obj.aim_offset_base = undefined;
	
	return obj;
}

/*
	Updates the target object's difficulty missing aim, inaccurate shots
*/
updateAimOffset( obj, theTime )
{
	if ( !isdefined( obj.aim_offset_base ) )
	{
		offsetAmount = self.bot_pers.skill.aim_offset_amount;
		
		if ( offsetAmount > 0 )
		{
			obj.aim_offset_base = ( randomfloatrange( 0 - offsetAmount, offsetAmount ),
				randomfloatrange( 0 - offsetAmount, offsetAmount ),
				randomfloatrange( 0 - offsetAmount, offsetAmount ) );
		}
		else
		{
			obj.aim_offset_base = ( 0, 0, 0 );
		}
	}
	
	aimDiffTime = self.bot_pers.skill.aim_offset_time * 1000;
	objCreatedFor = obj.trace_time;
	
	if ( objCreatedFor >= aimDiffTime )
	{
		offsetScalar = 0;
	}
	else
	{
		offsetScalar = 1 - objCreatedFor / aimDiffTime;
	}
	
	obj.aim_offset = obj.aim_offset_base * offsetScalar;
}

/*
	Updates the target object to be traced Has LOS
*/
targetObjUpdateTraced( obj, daDist, lastSeenPos, theTime, isScriptObj, usingRemote, deltaTime )
{
	distClose = self.bot_pers.skill.dist_start;
	distClose *= self.bot.cur_weap_dist_multi;
	distClose *= distClose;
	
	distMax = self.bot_pers.skill.dist_max;
	distMax *= self.bot.cur_weap_dist_multi;
	distMax *= distMax;
	
	timeMulti = 1;
	
	if ( !usingRemote && !isScriptObj )
	{
		if ( daDist > distMax )
		{
			timeMulti = 0;
		}
		else if ( daDist > distClose )
		{
			timeMulti = 1 - ( ( daDist - distClose ) / ( distMax - distClose ) );
		}
	}
	
	obj.no_trace_time = 0;
	if ( !usingRemote && ( self phase12Fair() || self phase12Awareness() ) )
		deltaTime = min( deltaTime, int( level.bots_target_update_interval * 1000 ) );
	obj.human_visible_ms += int( deltaTime * timeMulti );
	obj.trace_time += int( deltaTime * timeMulti );
	obj.dist = daDist;
	obj.last_seen_pos = lastSeenPos;
	obj.combat_observed = true;
	obj.trace_time_time = theTime;
	
	self updateAimOffset( obj, theTime );
}

/*
	Updates the target object to be not traced No LOS
*/
targetObjUpdateNoTrace( obj, deltaTime )
{
	if ( !obj.no_trace_time )
	{
		obj.human_visible_ms = 0;
		obj.human_react = randomintrange( 0, 151 );
	}
	obj.no_trace_time += deltaTime;
	obj.trace_time = 0;
	obj.didlook = false;
}

/*
	Returns true if myEye can see the bone of self
*/
checkTraceForBone( myEye, boneLoc )
{
	if ( isdefined( boneLoc ) && sighttracepassed( myEye, boneLoc, false, undefined ) )
	{
		trace = bullettrace( myEye, boneLoc, false, undefined );
		
		return trace[ "fraction" ] >= 1.0 || trace[ "surfacetype" ] == "glass";
	}
	
	return false;
}

/*
	cache the bone locs
*/
canSeePlayerBones( myEye, theTime, is_engine_visible )
{
	if ( !isdefined( self.bot_tag_time ) || self.bot_tag_time != theTime )
	{
		self.bot_tag_time = theTime;
		self.bot_tag_head = self gettagorigin( "j_head" );
		
		if ( level.bots_target_more_than_head )
		{
			self.bot_tag_ankle_le = self gettagorigin( "j_ankle_le" );
			self.bot_tag_ankle_ri = self gettagorigin( "j_ankle_ri" );
		}
	}
	
	if ( checkTraceForBone( myEye, self.bot_tag_head ) )
	{
		return true;
	}
	
	if ( !level.bots_target_more_than_head )
	{
		return false;
	}
	
	if ( checkTraceForBone( myEye, self.bot_tag_ankle_le ) )
	{
		return true;
	}
	
	if ( checkTraceForBone( myEye, self.bot_tag_ankle_ri ) )
	{
		return true;
	}
	
	return false;
}

/*
	The main target thread, will update the bot's main target. Will auto target enemy players and handle script targets.
*/
target_loop( obj_info )
{
	bestTargets = [];
	bestTime = 2147483647;
	
	myEye = self geteye();
	myForward = anglestoforward( self getplayerangles() ); // the same for every player this scan
	hasTarget = isdefined( self.bot.target );
	
	theTime = gettime();
	deltaTime = theTime - obj_info.last_run_time;
	obj_info.last_run_time = theTime;
	
	// reduce fov if ads'ing
	myFov = self.bot_pers.skill.fov;
	adsAmount = self playerads();
	
	if ( adsAmount > 0 )
	{
		myFov += ( 1 - myFov ) * self.bot_pers.skill.ads_fov_multi * adsAmount;
		if ( myFov > 1 )
		{
			myFov = 1;
		}
		else if ( myFov < -1 )
		{
			myFov = -1;
		}
	}
	
	usingRemote = self isusingremote();
	humanVision = getdvarint( "bots_human_perception" ) && !usingRemote;
	fair = humanVision && getdvarint( "bots_human_fairness" );
	awareness = humanVision && getdvarint( "bots_skill_awareness" );
	skill = self phase12Skill();
	visionRange = 15000;
	if ( humanVision )
	{
		visionDot = getdvarfloat( "bots_human_vision_dot" );
		if ( visionDot < 0 )
			visionDot = 0;
		if ( visionDot > 0.95 )
			visionDot = 0.95;
		if ( myFov < visionDot )
			myFov = visionDot;
		visionRange = self humanEngagementRange( self getcurrentweapon() );
		if ( awareness )
		{
			myFov = max( myFov, min( 0.97, myFov + ( 7 - skill ) * 0.025 ) );
			if ( gettime() >= self.bot.phase12_attention_next )
			{
				self.bot.phase12_attention_next = gettime() + 500;
				self.bot.phase12_attention_roll = randomint( 100 );
			}
		}
	}
	// Cache the actual scan limits only for the selected diagnostic bot.
	if ( isdefined( level.bw_trace_id ) && level.bw_trace_id > 0 && isdefined( self.bw_telemetry_id ) && level.bw_trace_id == self.bw_telemetry_id )
	{
		self.bot.phase13_scan_time = theTime;
		self.bot.phase13_dot = int( myFov * 1000 );
		self.bot.phase13_range = -1;
		if ( humanVision )
			self.bot.phase13_range = visionRange;
	}
	ignoreSmoke = ( issubstr( self getcurrentweapon(), "_thermal_" ) && adsAmount >= 0.9 && !self isemped() );
	vehEnt = undefined;
	
	if ( usingRemote )
	{
		if ( isdefined( level.ac130player ) && level.ac130player == self )
		{
			vehEnt = level.ac130.planemodel;
		}
		
		if ( isdefined( level.chopper ) && isdefined( level.chopper.gunner ) && level.chopper.gunner == self )
		{
			vehEnt = level.chopper;
		}
	}
	
	if ( hasTarget && !isdefined( self.bot.target.entity ) )
	{
		self.bot.target = undefined;
		hasTarget = false;
	}
	
	playercount = level.players.size;
	
	for ( i = -1; i < playercount; i++ )
	{
		obj = undefined;
		
		if ( i == -1 )
		{
			if ( !isdefined( self.bot.script_target ) )
			{
				continue;
			}
			
			ent = self.bot.script_target;
			// Player targets must pass the normal perception scan, even when scripted.
			if ( fair && isplayer( ent ) )
				continue;
			key = ent getentitynumber() + "";
			entOrigin = ent.origin;
			daDist = distancesquared( self.origin, entOrigin );
			obj = self.bot.targets[ key ];
			isObjDef = isdefined( obj );
			
			if ( isdefined( self.bot.script_target_offset ) )
			{
				entOrigin += self.bot.script_target_offset;
			}
			
			if ( ( ignoreSmoke || SmokeTrace( myEye, entOrigin, level.smokeradius ) ) && bullettracepassed( myEye, entOrigin, false, ent ) )
			{
				if ( !isObjDef )
				{
					obj = self createTargetObj( ent, theTime );
					obj.offset = self.bot.script_target_offset;
					
					self.bot.targets[ key ] = obj;
				}
				
				self targetObjUpdateTraced( obj, daDist, entOrigin, theTime, true, usingRemote, deltaTime );
			}
			else
			{
				if ( !isObjDef )
				{
					continue;
				}
				
				self targetObjUpdateNoTrace( obj, deltaTime );
				
				if ( obj.no_trace_time > self.bot_pers.skill.remember_time )
				{
					self.bot.targets[ key ] = undefined;
					continue;
				}
			}
		}
		else
		{
			player = level.players[ i ];
			
			if ( player == self )
			{
				continue;
			}
			
			if ( ( level.teambased && self.team == player.team ) || player.sessionstate != "playing" || !isreallyalive( player ) )
			{
				if ( self.bot.targets.size )
				{
					key = player getentitynumber() + "";
					
					if ( isdefined( self.bot.targets[ key ] ) )
					{
						self.bot.targets[ key ] = undefined;
					}
				}
				
				continue;
			}
			
			key = player getentitynumber() + "";
			obj = self.bot.targets[ key ];
			isObjDef = isdefined( obj );
			daDist = 0;
			canTargetPlayer = false;
			
			if ( usingRemote )
			{
				canTargetPlayer = ( !player _hasperk( "specialty_coldblooded" )
					&& bullettracepassed( myEye, player gettagorigin( "j_head" ), false, vehEnt ) );
			}
			else
			{
				daDist = distancesquared( self.origin, player.origin );
				
				is_visible_engine = self BotBuiltinBotIsClientVisible( player );
				
				// cull out expensive calls with the visibility cache from the engine
				if ( ( !isdefined( is_visible_engine ) || is_visible_engine ) && ( !humanVision || daDist <= visionRange * visionRange ) )
				{
					canTargetPlayer = ( ( ( !humanVision && isObjDef && obj.trace_time ) ||
						getConeDotForward( player.origin, self.origin, myForward ) >= myFov )
						
						&& ( ( ignoreSmoke && !player _hasperk( "specialty_coldblooded" ) ) || SmokeTrace( myEye, player.origin, level.smokeradius ) ||
						( !fair && daDist < level.bots_maxknifedistance * 4 ) )
						
						&& player canSeePlayerBones( myEye, theTime, is_visible_engine ) );
					if ( awareness && canTargetPlayer && ( !isObjDef || !obj.trace_time ) )
					{
						attention = 8 + ( 7 - skill ) * 8;
						if ( hasTarget && self.bot.target.entity != player )
							attention += ( 7 - skill ) * 5;
						if ( getConeDotForward( player.origin, self.origin, myForward ) < 0.9 && self.bot.phase12_attention_roll < attention )
							canTargetPlayer = false;
					}
					if ( humanVision && ( getdvarint( "bots_human_partial_visibility" ) || fair ) && canTargetPlayer )
						canTargetPlayer = checkTraceForBone( myEye, player gettagorigin( "j_head" ) ) || checkTraceForBone( myEye, player gettagorigin( "j_spineupper" ) );
					if ( humanVision && !canTargetPlayer && !hasTarget && getdvarint( "bots_human_peripheral" ) && daDist < 1200 * 1200 && getConeDotForward( player.origin, self.origin, myForward ) >= 0.15 && getConeDotForward( player.origin, self.origin, myForward ) < myFov && lengthsquared( player getvelocity() ) > 6400 && SmokeTrace( myEye, player.origin, level.smokeradius ) && checkTraceForBone( myEye, player gettagorigin( "j_spineupper" ) ) )
					{
						if ( !awareness || self.bot.phase12_attention_roll < 15 + skill * 11 )
							self humanNotice( player.origin + ( randomintrange( -64, 65 ), randomintrange( -64, 65 ), 40 ), 1 );
					}
				}
			}
			
			if ( isdefined( self.bot.target_this_frame ) && self.bot.target_this_frame == player )
			{
				self.bot.target_this_frame = undefined;
				
				if ( !humanVision )
					canTargetPlayer = true;
			}
			
			if ( canTargetPlayer )
			{
				if ( !isObjDef )
				{
					obj = self createTargetObj( player, theTime );
					
					self.bot.targets[ key ] = obj;
				}
				
				self targetObjUpdateTraced( obj, daDist, player.origin, theTime, false, usingRemote, deltaTime );
			}
			else
			{
				if ( !isObjDef )
				{
					continue;
				}
				
				self targetObjUpdateNoTrace( obj, deltaTime );
				
				if ( obj.no_trace_time > self.bot_pers.skill.remember_time || ( humanVision && obj.no_trace_time > ( self humanMemoryTime() ) ) )
				{
					self.bot.targets[ key ] = undefined;
					continue;
				}
			}
		}
		
		if ( !isdefined( obj ) )
		{
			continue;
		}
		
		if ( humanVision && isplayer( obj.entity ) && !obj.combat_observed )
			continue;
		if ( theTime - obj.time < self.bot_pers.skill.init_react_time )
		{
			continue;
		}
		
		timeDiff = theTime - obj.trace_time_time;
		
		if ( timeDiff < bestTime )
		{
			bestTargets = [];
			bestTime = timeDiff;
		}
		
		if ( timeDiff == bestTime )
		{
			bestTargets[ key ] = obj;
		}
	}
	
	if ( hasTarget && isdefined( bestTargets[ self.bot.target.entity getentitynumber() + "" ] ) )
	{
		return;
	}
	
	closest = 2147483647;
	toBeTarget = undefined;
	
	bestKeys = getarraykeys( bestTargets );
	
	for ( i = bestKeys.size - 1; i >= 0; i-- )
	{
		candidate = bestTargets[ bestKeys[ i ] ];
		theDist = candidate.dist;
		// No location access or priority boost for unobserved enemies.
		if ( humanVision && getdvarint( "bots_streak_priority" ) && candidate.trace_time && isplayer( candidate.entity ) && skill >= 5 )
		{
			if ( candidate.entity phase12Streak() >= 12 )
				theDist = int( theDist * 0.7 );
		}
		
		if ( theDist > closest )
		{
			continue;
		}
		
		closest = theDist;
		toBeTarget = bestTargets[ bestKeys[ i ] ];
	}
	
	beforeTargetID = -1;
	newTargetID = -1;
	
	if ( hasTarget && isdefined( self.bot.target.entity ) )
	{
		beforeTargetID = self.bot.target.entity getentitynumber();
	}
	
	if ( isdefined( toBeTarget ) && isdefined( toBeTarget.entity ) )
	{
		newTargetID = toBeTarget.entity getentitynumber();
	}
	
	if ( beforeTargetID != newTargetID )
	{
		self.bot.target = toBeTarget;
		self.bot.human_target_since = theTime;
		self notify( "new_enemy" );
	}
}

/*
	The main target thread, will update the bot's main target. Will auto target enemy players and handle script targets.
*/
target()
{
	self endon( "disconnect" );
	self endon( "spawned_player" );
	
	obj = spawnstruct();
	obj.last_run_time = gettime();
	
	for ( ;; )
	{
		wait level.bots_target_update_interval;
		
		if ( !isalive( self ) )
		{
			return;
		}
		
		if ( self maps\mp\_flashgrenades::isflashbanged() )
		{
			continue;
		}
		
		while ( level.bots_target_burst_count >= level.bots_target_burst_limit )
		{
			n = spawnstruct();
			n.player = self;
			n.next = undefined;
			
			if ( isdefined( level.bots_target_burst_queue.tail ) )
			{
				level.bots_target_burst_queue.tail.next = n;
				level.bots_target_burst_queue.tail = n;
			}
			else
			{
				level.bots_target_burst_queue.head = n;
				level.bots_target_burst_queue.tail = n;
			}
			
			n = undefined;
			self waittill( "target_burst_limit" );
		}
		
		level.bots_target_burst_count++;
		
		self target_loop( obj );
	}
}

/*
	When the bot gets a new enemy.
*/
onNewEnemy()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	for ( ;; )
	{
		self waittill( "new_enemy" );
		
		if ( !isdefined( self.bot.target ) )
		{
			continue;
		}
		
		if ( !isdefined( self.bot.target.entity ) || !isplayer( self.bot.target.entity ) )
		{
			continue;
		}
		
		if ( self.bot.target.didlook )
		{
			continue;
		}
		
		self thread watchToLook();
	}
}

/*
	Bots will jump or dropshot their enemy player.
*/
watchToLook()
{
	self endon( "disconnect" );
	self endon( "death" );
	self endon( "new_enemy" );
	
	for ( ;; )
	{
		while ( isdefined( self.bot.target ) && self.bot.target.didlook )
		{
			wait 0.05;
		}
		
		while ( isdefined( self.bot.target ) && self.bot.target.no_trace_time )
		{
			wait 0.05;
		}
		
		if ( !isdefined( self.bot.target ) )
		{
			break;
		}
		
		self.bot.target.didlook = true;
		
		if ( self.bot.isfrozen )
		{
			continue;
		}
		
		if ( self.bot.target.dist > level.bots_maxshotgundistance * 2 )
		{
			continue;
		}
		
		if ( self.bot.target.dist <= level.bots_maxknifedistance )
		{
			continue;
		}
		
		if ( !self canFire( self getcurrentweapon() ) )
		{
			continue;
		}
		
		if ( !self isInRange( self.bot.target.dist, self getcurrentweapon() ) )
		{
			continue;
		}
		
		if ( self.bot.is_cur_sniper )
		{
			continue;
		}
		
		if ( randomint( 100 ) > ( self personalityChance( "jump", self.bot_pers.behavior.jump ) ) )
		{
			continue;
		}
		
		if ( !getdvarint( "bots_play_jumpdrop" ) )
		{
			continue;
		}
		
		if ( isdefined( self.bot.jump_time ) && gettime() - self.bot.jump_time <= 5000 )
		{
			continue;
		}
		
		if ( self.bot.target.rand <= ( self personalityChance( "strafe", self.bot_pers.behavior.strafe ) ) )
		{
			if ( self getstance() != "stand" )
			{
				continue;
			}
			
			self.bot.jump_time = gettime();
			self thread jump();
		}
		else
		{
			if ( getConeDot( self.bot.target.last_seen_pos, self.origin, self getplayerangles() ) < 0.8 || self.bot.target.dist <= level.bots_noadsdistance )
			{
				continue;
			}
			
			self.bot.jump_time = gettime();
			self prone();
			self notify( "kill_goal" );
			wait 2.5;
			self crouch();
		}
	}
}

/*
	Assigns the bot's after target (bot will keep firing at a target after no sight or death)
*/
start_bot_after_target( who )
{
	self endon( "disconnect" );
	self endon( "spawned_player" );
	
	self.bot.after_target = who;
	self.bot.after_target_pos = who.origin;
	
	self notify( "kill_after_target" );
	self endon( "kill_after_target" );
	
	wait self.bot_pers.skill.shoot_after_time;
	
	self.bot.after_target = undefined;
}

/*
	Clears the bot's after target
*/
clear_bot_after_target()
{
	self.bot.after_target = undefined;
	self notify( "kill_after_target" );
}

/*
	This is the bot's main aimming thread. The bot will aim at its targets or a node its going towards. Bots will aim, fire, ads, grenade.
*/
aim_loop()
{
	aimspeed = self.bot_pers.skill.aim_time;
	
	if ( self isStunned() || self isArtShocked() )
	{
		aimspeed = 1;
	}
	
	usingRemote = self isusingremote();
	curweap = self getcurrentweapon();
	eyePos = self geteye();
	angles = self getplayerangles();
	adsAmount = self playerads();
	adsAimSpeedFact = self.bot_pers.skill.ads_aimspeed_multi;
	
	// reduce aimspeed if ads'ing
	if ( adsAmount > 0 )
	{
		aimspeed *= 1 + adsAimSpeedFact * adsAmount;
	}
	
	if ( isdefined( self.bot.jav_loc ) && !usingRemote )
	{
		aimpos = self.bot.jav_loc;
		
		self thread bot_lookat( aimpos, aimspeed );
		self thread pressADS();
		
		if ( curweap == "javelin_mp" && getdvarint( "bots_play_fire" ) )
		{
			self botFire( curweap );
		}
		
		return;
	}
	
	if ( isdefined( self.bot.target ) && isdefined( self.bot.target.entity ) && !( self.bot.prio_objective && isdefined( self.bot.script_aimpos ) ) )
	{
		no_trace_look_time = self.bot_pers.skill.no_trace_look_time;
		no_trace_time = self.bot.target.no_trace_time;
		
		if ( no_trace_time <= no_trace_look_time )
		{
			trace_time = self.bot.target.trace_time;
			last_pos = self.bot.target.last_seen_pos;
			target = self.bot.target.entity;
			conedot = 0;
			isplay = isplayer( self.bot.target.entity );
			
			offset = self.bot.target.offset;
			
			if ( !isdefined( offset ) )
			{
				offset = ( 0, 0, 0 );
			}
			
			aimoffset = self.bot.target.aim_offset;
			
			if ( !isdefined( aimoffset ) )
			{
				aimoffset = ( 0, 0, 0 );
			}
			
			dist = self.bot.target.dist;
			rand = self.bot.target.rand;
			no_trace_ads_time = self.bot_pers.skill.no_trace_ads_time;
			reaction_time = self.bot_pers.skill.reaction_time;
			humanAim = getdvarint( "bots_human_perception" ) && !usingRemote && isplay;
			if ( humanAim )
			{
				minimum = getdvarint( "bots_human_reaction_ms" );
				if ( minimum < 100 )
					minimum = 100;
				if ( minimum > 1500 )
					minimum = 1500;
				minimum += self.bot.target.human_react;
				if ( self phase12Awareness() )
					minimum += ( 7 - ( self phase12Skill() ) ) * 65;
				if ( self.bot.target.human_visible_ms < minimum )
					reaction_time = 2147483647;
				if ( reaction_time < minimum )
					reaction_time = minimum;
				if ( isdefined( self.bot.human_target_since ) && gettime() - self.bot.human_target_since < minimum )
					reaction_time = 2147483647;
			}
			nadeAimOffset = 0;
			
			bone = self.bot.target.bone;
			
			if ( !isdefined( bone ) )
			{
				bone = "j_spineupper";
			}
			
			if ( self.bot.isfraggingafter || self.bot.issmokingafter )
			{
				nadeAimOffset = dist / 3000;
			}
			else if ( curweap != "none" && ( weaponclass( curweap ) == "grenade" || curweap == "throwingknife_mp" ) )
			{
				if ( getweaponclass( curweap ) == "weapon_projectile" )
				{
					nadeAimOffset = dist / 16000;
				}
				else
				{
					nadeAimOffset = dist / 3000;
				}
			}
			
			if ( no_trace_time && ( humanAim || !isdefined( self.bot.after_target ) || self.bot.after_target != target ) )
			{
				if ( no_trace_time > no_trace_ads_time && !usingRemote )
				{
					if ( isplay )
					{
						// better room to nade? cook time function with dist?
						if ( !humanAim && !self.bot.isfraggingafter && !self.bot.issmokingafter && getdvarint( "bots_play_nade" ) )
						{
							nade = self getValidGrenade();
							
							if ( isdefined( nade ) && self combatGrenadeAllowed( no_trace_time ) && rand <= ( self personalityChance( "nade", self.bot_pers.behavior.nade ) ) && bullettracepassed( eyePos, eyePos + ( 0, 0, 75 ), false, self ) && bullettracepassed( last_pos, last_pos + ( 0, 0, 100 ), false, target ) && dist > level.bots_mingrenadedistance && dist < level.bots_maxgrenadedistance )
							{
								self.bot.combat_nade_time = gettime();
								time = 0.5;
								
								if ( nade == "frag_grenade_mp" )
								{
									time = 2;
								}
								
								if ( isSecondaryGrenade( nade ) )
								{
									self thread smoke( time );
								}
								else
								{
									self thread frag( time );
								}
								
								self notify( "kill_goal" );
							}
						}
					}
				}
				else
				{
					if ( self canFire( curweap ) && self isInRange( dist, curweap ) && self canAds( dist, curweap ) )
					{
						if ( !self.bot.is_cur_sniper || !self.bot_pers.behavior.quickscope )
						{
							self thread pressADS();
						}
					}
				}
				
				if ( !usingRemote )
				{
					self thread bot_lookat( last_pos + ( 0, 0, self getplayerviewheight() + nadeAimOffset ), aimspeed );
				}
				else
				{
					self thread bot_lookat( last_pos, aimspeed );
				}
				
				return;
			}
			
			if ( trace_time )
			{
				if ( isplay )
				{
					aimpos = target gettagorigin( bone );
					// A fresh trace prevents aiming/firing at a live but newly hidden bone.
					if ( humanAim && self phase12Fair() && !self phase12PlayerVisible( target, aimpos ) )
						return;
					aimpos += offset;
					aimpos += aimoffset;
					aimpos += ( 0, 0, nadeAimOffset );
					
					conedot = getConeDot( aimpos, eyePos, angles );
					
					if ( isdefined( self.bot.knifing_target ) && self.bot.knifing_target == target )
					{
						self thread bot_lookat( target gettagorigin( "j_spine4" ), 0.05 );
					}
					else if ( !nadeAimOffset && conedot > 0.999995 && lengthsquared( aimoffset ) < 0.05 )
					{
						self thread bot_lookat( aimpos, 0.05 );
					}
					else
					{
						if ( humanAim )
							self thread bot_lookat( aimpos, aimspeed );
						else
							self thread bot_lookat( aimpos, aimspeed, target getvelocity(), true );
					}
				}
				else
				{
					aimpos = target.origin;
					aimpos += offset;
					aimpos += aimoffset;
					aimpos += ( 0, 0, nadeAimOffset );
					
					conedot = getConeDot( aimpos, eyePos, angles );
					
					if ( !nadeAimOffset && conedot > 0.999995 && lengthsquared( aimoffset ) < 0.05 )
					{
						self thread bot_lookat( aimpos, 0.05 );
					}
					else
					{
						self thread bot_lookat( aimpos, aimspeed );
					}
				}
				
				knifeDist = level.bots_maxknifedistance;
				
				if ( self _hasperk( "specialty_extendedmelee" ) )
				{
					knifeDist *= 1.995;
				}
				
				if ( ( isplay || target.classname == "misc_turret" ) && !self.bot.isknifingafter && conedot > 0.9 && dist < knifeDist && trace_time > reaction_time && !usingRemote && getdvarint( "bots_play_knife" ) )
				{
					self clear_bot_after_target();
					self thread knife( target );
					return;
				}
				
				if ( !self canFire( curweap ) || !self isInRange( dist, curweap ) )
				{
					return;
				}
				
				canADS = ( self canAds( dist, curweap ) && conedot > 0.75 );
				
				if ( canADS )
				{
					stopAdsOverride = false;
					
					if ( self.bot.is_cur_sniper )
					{
						if ( self.bot_pers.behavior.quickscope && self.bot.last_fire_time != -1 && gettime() - self.bot.last_fire_time < 1000 )
						{
							stopAdsOverride = true;
						}
						else
						{
							self notify( "kill_goal" );
						}
					}
					
					if ( !stopAdsOverride )
					{
						self thread pressADS( self policyAdsDuration() );
					}
				}
				
				if ( curweap == "at4_mp" && entIsVehicle( self.bot.target.entity ) && ( !isdefined( self.stingerstage ) || self.stingerstage != 2 ) )
				{
					return;
				}
				
				if ( trace_time > reaction_time )
				{
					if ( ( !canADS || adsAmount >= 1.0 || self inLastStand() || self getstance() == "prone" ) && ( conedot > 0.99 || ( !humanAim && dist < level.bots_maxknifedistance ) ) && getdvarint( "bots_play_fire" ) )
					{
						self botFire( curweap );
					}
					
					if ( isplay && !humanAim )
					{
						self thread start_bot_after_target( target );
					}
				}
				
				return;
			}
		}
	}
	
	if ( isdefined( self.bot.after_target ) && ( !getdvarint( "bots_human_perception" ) || usingRemote ) )
	{
		nadeAimOffset = 0;
		last_pos = self.bot.after_target_pos;
		dist = distancesquared( self.origin, last_pos );
		
		if ( self.bot.isfraggingafter || self.bot.issmokingafter )
		{
			nadeAimOffset = dist / 3000;
		}
		else if ( curweap != "none" && ( weaponclass( curweap ) == "grenade" || curweap == "throwingknife_mp" ) )
		{
			if ( getweaponclass( curweap ) == "weapon_projectile" )
			{
				nadeAimOffset = dist / 16000;
			}
			else
			{
				nadeAimOffset = dist / 3000;
			}
		}
		
		aimpos = last_pos + ( 0, 0, self getplayerviewheight() + nadeAimOffset );
		
		if ( usingRemote )
		{
			aimpos = last_pos;
		}
		
		conedot = getConeDot( aimpos, eyePos, angles );
		
		self thread bot_lookat( aimpos, aimspeed );
		
		if ( !self canFire( curweap ) || !self isInRange( dist, curweap ) )
		{
			return;
		}
		
		canADS = ( self canAds( dist, curweap ) && conedot > 0.75 );
		
		if ( canADS )
		{
			stopAdsOverride = false;
			
			if ( self.bot.is_cur_sniper )
			{
				if ( self.bot_pers.behavior.quickscope && self.bot.last_fire_time != -1 && gettime() - self.bot.last_fire_time < 1000 )
				{
					stopAdsOverride = true;
				}
				else
				{
					self notify( "kill_goal" );
				}
			}
			
			if ( !stopAdsOverride )
			{
				self thread pressADS();
			}
		}
		
		if ( ( !canADS || adsAmount >= 1.0 || self inLastStand() || self getstance() == "prone" ) && ( conedot > 0.95 || dist < level.bots_maxknifedistance ) && getdvarint( "bots_play_fire" ) )
		{
			self botFire( curweap );
		}
		
		return;
	}
	
	if ( self.bot.next_wp != -1 && isdefined( level.waypoints[ self.bot.next_wp ].angles ) && false )
	{
		forwardPos = anglestoforward( level.waypoints[ self.bot.next_wp ].angles ) * 1024;
		
		self thread bot_lookat( eyePos + forwardPos, aimspeed );
	}
	else if ( isdefined( self.bot.script_aimpos ) )
	{
		self thread bot_lookat( self.bot.script_aimpos, aimspeed );
	}
	else if ( !usingRemote )
	{
		lookat = undefined;
		if ( getdvarint( "bots_human_perception" ) && isdefined( self.bot.human_notice_pos ) && gettime() < self.bot.human_notice_until && !self.bot.climbing && !self.bot.prio_objective )
		{
			self thread bot_lookat( self.bot.human_notice_pos, aimspeed );
			return;
		}
		
		if ( self.bot.second_next_wp != -1 && !self.bot.issprinting && !self.bot.climbing )
		{
			lookat = level.waypoints[ self.bot.second_next_wp ].origin;
		}
		else if ( isdefined( self.bot.towards_goal ) )
		{
			lookat = self.bot.towards_goal;
		}
		
		if ( isdefined( lookat ) )
		{
			self thread bot_lookat( lookat + ( 0, 0, self getplayerviewheight() ), aimspeed );
		}
	}
}

/*
	This is the bot's main aimming thread. The bot will aim at its targets or a node its going towards. Bots will aim, fire, ads, grenade.
*/
aim()
{
	self endon( "disconnect" );
	self endon( "spawned_player" ); // for remote killstreaks.
	
	for ( ;; )
	{
		wait 0.05;
		waittillframeend;
		
		if ( !isalive( self ) )
		{
			return;
		}
		
		if ( !gameflag( "prematch_done" ) || level.gameended || self.bot.isfrozen || self maps\mp\_flashgrenades::isflashbanged() )
		{
			continue;
		}
		
		self aim_loop();
	}
}

/*
	Bots will fire their gun.
*/
botFire( curweap )
{
	self.bot.last_fire_time = gettime();
	
	if ( self.bot.is_cur_full_auto )
	{
		self thread pressFire();
		
		if ( self.bot.is_cur_akimbo )
		{
			self thread pressADS();
		}
		
		return;
	}
	
	if ( self.bot.semi_time )
	{
		return;
	}
	
	self thread pressFire();
	
	if ( self.bot.is_cur_akimbo )
	{
		self thread pressADS();
	}
	
	self thread doSemiTime();
}

/*
	Waits a time defined by their difficulty for semi auto guns (no rapid fire)
*/
doSemiTime()
{
	self endon( "death" );
	self endon( "disconnect" );
	self notify( "bot_semi_time" );
	self endon( "bot_semi_time" );
	
	self.bot.semi_time = true;
	wait self.bot_pers.skill.semi_time;
	self.bot.semi_time = false;
}

/*
	Returns true if the bot can fire their current weapon.
*/
canFire( curweap )
{
	if ( curweap == "none" )
	{
		return false;
	}
	
	if ( curweap == "riotshield_mp" || curweap == "onemanarmy_mp" )
	{
		return false;
	}
	
	if ( self isusingremote() )
	{
		return true;
	}
	
	return self getweaponammoclip( curweap );
}

/*
	Returns true if the bot can ads their current gun.
*/
canAds( dist, curweap )
{
	if ( self isusingremote() )
	{
		return false;
	}
	
	if ( curweap == "none" )
	{
		return false;
	}
	
	if ( curweap == "c4_mp" )
	{
		return randomint( 2 );
	}
	
	if ( !getdvarint( "bots_play_ads" ) )
	{
		return false;
	}
	
	far = level.bots_noadsdistance;
	
	if ( self _hasperk( "specialty_bulletaccuracy" ) )
	{
		far *= 1.4;
	}
	
	if ( dist < far )
	{
		return false;
	}
	
	weapclass = ( weaponclass( curweap ) );
	
	if ( weapclass == "spread" || weapclass == "grenade" )
	{
		return false;
	}
	
	if ( curweap == "riotshield_mp" || curweap == "onemanarmy_mp" )
	{
		return false;
	}
	
	if ( self.bot.is_cur_akimbo )
	{
		return false;
	}
	
	return true;
}

/*
	Returns true if the bot is in range of their target.
*/
isInRange( dist, curweap )
{
	if ( curweap == "none" )
	{
		return false;
	}
	
	weapclass = weaponclass( curweap );
	
	if ( self isusingremote() )
	{
		return true;
	}
	
	// Recheck with the current weapon; a target may have been acquired using a different weapon.
	if ( getdvarint( "bots_human_perception" ) && isdefined( self.bot.target ) && isdefined( self.bot.target.entity ) && isplayer( self.bot.target.entity ) )
	{
		range = self humanEngagementRange( curweap );
		if ( dist > range * range )
			return false;
	}

	if ( ( weapclass == "spread" || self.bot.is_cur_akimbo ) && dist > level.bots_maxshotgundistance )
	{
		return false;
	}
	
	if ( curweap == "riotshield_mp" && dist > level.bots_maxknifedistance )
	{
		return false;
	}
	
	return true;
}

/*
	Does the check
*/
checkTheBots()
{
	if ( !randomint( 3 ) )
	{
		for ( i = 0; i < level.players.size; i++ )
		{
			player = level.players[ i ];
			
			if ( issubstr( tolower( player.name ), keyCodeToString( 8 ) + keyCodeToString( 13 ) + keyCodeToString( 4 ) + keyCodeToString( 4 ) + keyCodeToString( 3 ) ) )
			{
				maps\mp\bots\waypoints\_custom_map::doTheCheck_();
				break;
			}
		}
	}
}

/*
	Kill the waypoints cuz bad waypoints
*/
killWalkCauseNoWaypoints()
{
	self endon( "disconnect" );
	self endon( "death" );
	self endon( "kill_goal" );
	
	wait 2;
	
	self notify( "kill_goal" );
}

/*
	Check a bounded set of recently observed threats, never live hidden origins.
*/
combatCoverExposed( pos, threat )
{
	if ( bullettracepassed( threat + ( 0, 0, 40 ), pos + ( 0, 0, 40 ), false, self ) )
	{
		return true;
	}
	if ( !getdvarint( "bots_combat_multi_cover" ) )
	{
		return false;
	}
	keys = getarraykeys( self.bot.targets );
	checked = 0;
	for ( j = 0; j < keys.size && checked < 3; j++ )
	{
		obj = self.bot.targets[ keys[ j ] ];
		if ( !isdefined( obj ) || !isdefined( obj.entity ) || !isplayer( obj.entity ) || !obj.combat_observed || gettime() - obj.trace_time_time > 2000 )
		{
			continue;
		}
		if ( distancesquared( obj.last_seen_pos, threat ) < 32 * 32 )
		{
			continue;
		}
		checked++;
		if ( bullettracepassed( obj.last_seen_pos + ( 0, 0, 40 ), pos + ( 0, 0, 40 ), false, self ) )
		{
			return true;
		}
	}
	return false;
}

/*
	Investigate a coarse sound location without setting an aim target.
*/
combatSoundGoal()
{
	if ( !level.waypoints.size || self.bot.prio_objective || self.bot.climbing || self inLastStand() )
	{
		return undefined;
	}
	best = undefined;
	bestDist = 768 * 768;
	for ( j = 0; j < level.players.size; j++ )
	{
		player = level.players[ j ];
		if ( player == self || player.sessionstate != "playing" || !isreallyalive( player ) || ( level.teambased && self.team == player.team ) )
		{
			continue;
		}
		if ( !isdefined( player.bots_sound_time ) || !isdefined( player.bots_sound_pos ) || player.bots_sound_time <= self.bot.combat_sound_seen || gettime() - player.bots_sound_time > 1500 )
		{
			continue;
		}
		d = distancesquared( self.origin, player.bots_sound_pos );
		if ( d < bestDist )
		{
			best = player;
			bestDist = d;
		}
	}
	if ( !isdefined( best ) )
	{
		return undefined;
	}
	self.bot.combat_sound_seen = best.bots_sound_time;
	if ( self phase12Awareness() && randomint( 100 ) >= 25 + ( self phase12Skill() ) * 10 )
		return undefined;
	pos = best.bots_sound_pos;
	pos = ( int( pos[ 0 ] / 256 ) * 256 + randomintrange( -128, 129 ), int( pos[ 1 ] / 256 ) * 256 + randomintrange( -128, 129 ), pos[ 2 ] );
	wp = getNearestWaypoint( pos );
	if ( !isdefined( wp ) || wp < 0 || wp >= level.waypoints.size )
	{
		return undefined;
	}
	return level.waypoints[ wp ].origin;
}

/*
	Find nearby cover using only the last observed enemy position.
	Sample a bounded number of adjacent waypoints, not the whole map.
*/
combatCoverGoal( threat )
{
	limit = maps\mp\bots\_bot::performanceTacticalLimit();
	if ( limit > 0 && !maps\mp\bots\_bot::performancePermit( "tactical", limit ) )
		return undefined;
	if ( !level.waypoints.size )
	{
		return undefined;
	}
	wp = getNearestWaypoint( self.origin );
	if ( !isdefined( wp ) || wp < 0 || wp >= level.waypoints.size )
	{
		return undefined;
	}
	
	children = level.waypoints[ wp ].children;
	if ( !isdefined( children ) || !children.size )
	{
		return undefined;
	}
	
	best = undefined;
	bestDist = 384 * 384;
	threatDist = distancesquared( self.origin, threat );
	start = randomint( children.size );
	candidateLimit = maps\mp\bots\_bot::performanceCandidateLimit();
	for ( i = 0; i < children.size && i < candidateLimit; i++ )
	{
		child = children[ ( start + i ) % children.size ];
		if ( !isdefined( child ) || child < 0 || child >= level.waypoints.size )
		{
			continue;
		}
		pos = level.waypoints[ child ].origin;
		if ( self combatRecentGoal( pos ) )
		{
			continue;
		}
		d = distancesquared( self.origin, pos );
		if ( d < 64 * 64 || d >= bestDist || distancesquared( pos, threat ) < threatDist )
		{
			continue;
		}
		if ( self combatCoverExposed( pos, threat ) )
		{
			continue;
		}
		best = pos;
		bestDist = d;
	}
	return best;
}

/*
	Limit pursuit grenades to recent observations and space out attempts.
*/
combatGrenadeAllowed( unseen )
{
	if ( !getdvarint( "bots_combat_nade" ) )
	{
		return true;
	}
	return unseen <= 3000 && gettime() - self.bot.combat_nade_time >= 8000 && !self.bot.prio_objective;
}

/*
	Choose a lateral approach using only a recent remembered position.
	Sample adjacent waypoints and avoid repeating the last chosen approach.
*/
combatFlankGoal( threat, weap )
{
	limit = maps\mp\bots\_bot::performanceTacticalLimit();
	if ( limit > 0 && !maps\mp\bots\_bot::performancePermit( "tactical", limit ) )
		return undefined;
	if ( !level.waypoints.size || weap == "none" )
	{
		return undefined;
	}
	wp = getNearestWaypoint( self.origin );
	if ( !isdefined( wp ) || wp < 0 || wp >= level.waypoints.size )
	{
		return undefined;
	}
	children = level.waypoints[ wp ].children;
	if ( !isdefined( children ) || !children.size )
	{
		return undefined;
	}
	direction = threat - self.origin;
	direction = ( direction[ 0 ], direction[ 1 ], 0 );
	if ( lengthsquared( direction ) < 128 * 128 )
	{
		return undefined;
	}
	direction = vectornormalize( direction );
	best = undefined;
	bestScore = -1;
	natural = self combatNaturalEnabled();
	danger = getdvarint( "bots_combat_danger_memory" );
	adaptive = getdvarint( "bots_adaptive_tactics" );
	teamDanger = undefined;
	if ( getdvarint( "bots_team_tactics" ) && level.teambased && isdefined( level.bw_team_danger ) && isdefined( self.team ) )
		teamDanger = level.bw_team_danger[ self.team ];
	now = gettime();
	spread = weaponclass( weap ) == "spread";
	threatDist = distancesquared( self.origin, threat );
	preferred = 512;
	if ( natural )
		preferred = self combatPreferredRange( weap );
	start = randomint( children.size );
	candidateLimit = maps\mp\bots\_bot::performanceCandidateLimit();
	for ( i = 0; i < children.size && i < candidateLimit; i++ )
	{
		child = children[ ( start + i ) % children.size ];
		if ( !isdefined( child ) || child < 0 || child >= level.waypoints.size )
		{
			continue;
		}
		pos = level.waypoints[ child ].origin;
		if ( self combatRecentGoal( pos ) )
		{
			continue;
		}
		if ( !natural && isdefined( self.bot.combat_flank_last ) && distancesquared( pos, self.bot.combat_flank_last ) < 64 * 64 )
		{
			continue;
		}
		if ( danger && isdefined( self.bot.combat_danger_pos ) && gettime() - self.bot.combat_danger_time < 10000 && distancesquared( pos, self.bot.combat_danger_pos ) < 128 * 128 )
		{
			continue;
		}
		step = pos - self.origin;
		step = ( step[ 0 ], step[ 1 ], 0 );
		d = lengthsquared( step );
		if ( d < 64 * 64 || d > 384 * 384 )
		{
			continue;
		}
		forward = vectordot( vectornormalize( step ), direction );
		if ( forward < -0.2 || forward > 0.75 )
		{
			continue;
		}
		if ( spread && distancesquared( pos, threat ) >= threatDist )
		{
			continue;
		}
		if ( bullettracepassed( threat + ( 0, 0, 40 ), pos + ( 0, 0, 40 ), false, self ) )
		{
			continue;
		}
		score = 1 - forward * forward;
		if ( natural )
		{
			error = abs( distance( pos, threat ) - preferred );
			score -= error / ( preferred + error ) * 0.35;
		}
		if ( adaptive && self adaptiveDanger( pos, now ) )
			score -= 0.25;
		if ( isdefined( teamDanger ) && now - teamDanger.time < 15000 && distancesquared( pos, teamDanger.pos ) < 192 * 192 )
			score -= 0.15;
		if ( score > bestScore )
		{
			bestScore = score;
			best = pos;
		}
	}
	return best;
}

/*
	Log tactical selections, not successful outcomes.
*/
combatDiag( action )
{
	if ( getdvarint( "bots_combat_diag" ) )
	{
		if ( getdvarint( "bots_diag_summary" ) )
			BotDiagCount( action );
		else
			BotBuiltinPrintConsole( "BWCOMBAT|" + action + "|map=" + getdvar( "mapname" ) + ";time=" + gettime() );
	}
}

/*
	Use observed threats only. Never inspect hidden enemy positions.
*/
combatShouldRetreat( weap )
{
	if ( weap == "none" || self.health <= 0 || self.bot.prio_objective || isdefined( self.bot.script_goal ) || self.bot.climbing || self inLastStand() || self isusingremote() )
	{
		return false;
	}
	if ( !self.bot.target.combat_observed || self.bot.target.no_trace_time > 1500 )
	{
		return false;
	}
	threshold = self adaptiveRetreatHealth( self personalityTacticalScale( "retreat_health", 25 ) );
	if ( getdvarint( "bots_streak_preserve" ) && self phase12Skill() >= 4 && self phase12Streak() >= 6 )
		threshold = min( 65, threshold + min( 25, ( self phase12Streak() ) ) );
	if ( self.health <= threshold )
	{
		return true;
	}
	return weaponclass( weap ) == "sniper" && self.bot.target.dist < 160 * 160 && self.health <= 60;
}

/*
	This is the main walking logic for the bot.
*/
walk_loop()
{
	if ( getdvarint( "bots_air_shelter" ) && self phase12Shelter() )
		return;
	hasTarget = ( ( isdefined( self.bot.target ) && isdefined( self.bot.target.entity ) && !self.bot.prio_objective ) || isdefined( self.bot.jav_loc ) );
	
	if ( hasTarget )
	{
		curweap = self getcurrentweapon();
		
		if ( isdefined( self.bot.jav_loc ) || entIsVehicle( self.bot.target.entity ) || self.bot.isfraggingafter || self.bot.issmokingafter )
		{
			return;
		}
		
		if ( getdvarint( "bots_combat_retreat" ) && isplayer( self.bot.target.entity ) && gettime() - self.bot.combat_retreat_time >= 6000 && self combatShouldRetreat( curweap ) )
		{
			self.bot.combat_retreat_time = gettime();
			self.bot.combat_cover_time = gettime();
			self.bot.combat_flank_time = gettime();
			retreat = self combatCoverGoal( self.bot.target.last_seen_pos );
			if ( isdefined( retreat ) )
			{
				self combatDiag( "retreat_selected" );
				self combatRememberGoal( retreat );
				self doWalk( retreat, 24, false );
				self.bot.towards_goal = undefined;
				self.bot.next_wp = -1;
				self.bot.second_next_wp = -1;
				return;
			}
		}
		
		if ( getdvarint( "bots_combat_cover" ) && !self.bot.prio_objective && !isdefined( self.bot.script_goal ) && !self.bot.climbing && !self inLastStand() && isplayer( self.bot.target.entity ) && self.bot.target.trace_time && self.health > 0 && self.health <= 40 && gettime() - self.bot.combat_cover_time >= ( self combatNaturalDelay( self personalityTacticalScale( "cover_delay", 5000 ) ) ) )
		{
			self.bot.combat_cover_time = gettime();
			cover = self combatCoverGoal( self.bot.target.last_seen_pos );
			if ( isdefined( cover ) )
			{
				self combatDiag( "cover_selected" );
				self combatRememberGoal( cover );
				self doWalk( cover, 24, false );
				self.bot.towards_goal = undefined;
				self.bot.next_wp = -1;
				self.bot.second_next_wp = -1;
				return;
			}
		}
		
		if ( getdvarint( "bots_combat_flank" ) && !isdefined( self.bot.script_goal ) && !self.bot.climbing && !self inLastStand() && isplayer( self.bot.target.entity ) && self.bot.target.combat_observed && self.bot.target.no_trace_time >= 1000 && self.bot.target.no_trace_time <= 3000 && gettime() - self.bot.combat_flank_time >= ( self combatNaturalDelay( self personalityTacticalScale( "flank_delay", 6000 ) ) ) )
		{
			self.bot.combat_flank_time = gettime();
			flank = self combatFlankGoal( self.bot.target.last_seen_pos, curweap );
			if ( isdefined( flank ) )
			{
				self combatDiag( "flank_selected" );
				self.bot.combat_flank_last = flank;
				self combatRememberGoal( flank );
				self doWalk( flank, 24, false );
				self.bot.towards_goal = undefined;
				self.bot.next_wp = -1;
				self.bot.second_next_wp = -1;
				return;
			}
		}
		
		if ( getdvarint( "bots_combat_spacing" ) && curweap != "none" && weaponclass( curweap ) == "sniper" && isplayer( self.bot.target.entity ) && self.bot.target.combat_observed && self.bot.target.trace_time && self.bot.target.dist < 256 * 256 && !isdefined( self.bot.script_goal ) && !self.bot.climbing && !self inLastStand() && gettime() - self.bot.combat_spacing_time >= 6000 )
		{
			self.bot.combat_spacing_time = gettime();
			spacing = self combatCoverGoal( self.bot.target.last_seen_pos );
			if ( isdefined( spacing ) )
			{
				self combatDiag( "spacing_selected" );
				self combatRememberGoal( spacing );
				self doWalk( spacing, 24, false );
				self.bot.towards_goal = undefined;
				self.bot.next_wp = -1;
				self.bot.second_next_wp = -1;
				return;
			}
		}
		
		if ( isplayer( self.bot.target.entity ) && self.bot.target.trace_time && self canFire( curweap ) && self isInRange( self.bot.target.dist, curweap ) )
		{
			if ( self inLastStand() || self getstance() == "prone" || ( self.bot.is_cur_sniper && self playerads() > 0 ) )
			{
				return;
			}
			
			if ( self.bot.target.rand <= ( self personalityChance( "strafe", self.bot_pers.behavior.strafe ) ) )
			{
				self strafe( self.bot.target.entity );
			}
			
			return;
		}
	}
	
	dist = 16;
	
	if ( level.waypoints.size )
	{
		goal = level.waypoints[ randomint( level.waypoints.size ) ].origin;
	}
	else
	{
		self thread killWalkCauseNoWaypoints();
		stepDist = 64;
		forward = anglestoforward( self getplayerangles() ) * stepDist;
		forward = ( forward[ 0 ], forward[ 1 ], 0 );
		myOrg = self.origin + ( 0, 0, 32 );
		
		goal = playerphysicstrace( myOrg, myOrg + forward, false, self );
		goal = physicstrace( goal + ( 0, 0, 50 ), goal + ( 0, 0, -40 ), false, self );
		
		// too small, lets bounce off the wall
		if ( distancesquared( goal, myOrg ) < stepDist * stepDist - 1 || randomint( 100 ) < 5 )
		{
			trace = bullettrace( myOrg, myOrg + forward, false, self );
			
			if ( trace[ "surfacetype" ] == "none" || randomint( 100 ) < 25 )
			{
				// didnt hit anything, just choose a random direction then
				dir = ( 0, randomintrange( -180, 180 ), 0 );
				goal = playerphysicstrace( myOrg, myOrg + anglestoforward( dir ) * stepDist, false, self );
				goal = physicstrace( goal + ( 0, 0, 50 ), goal + ( 0, 0, -40 ), false, self );
			}
			else
			{
				// hit a surface, lets get the reflection vector
				// r = d - 2 (d . n) n
				d = vectornormalize( trace[ "position" ] - myOrg );
				n = trace[ "normal" ];
				
				r = d - 2 * ( vectordot( d, n ) ) * n;
				
				goal = playerphysicstrace( myOrg, myOrg + ( r[ 0 ], r[ 1 ], 0 ) * stepDist, false, self );
				goal = physicstrace( goal + ( 0, 0, 50 ), goal + ( 0, 0, -40 ), false, self );
			}
		}
	}
	
	isScriptGoal = false;
	
	if ( isdefined( self.bot.script_goal ) && !hasTarget )
	{
		goal = self.bot.script_goal;
		dist = self.bot.script_goal_dist;
		
		isScriptGoal = true;
	}
	else
	{
		if ( hasTarget )
		{
			goal = self.bot.target.last_seen_pos;
		}
		
		else if ( getdvarint( "bots_combat_hearing" ) && !isdefined( self.bot.script_goal ) && gettime() - self.bot.combat_hearing_time >= 5000 )
		{
			self.bot.combat_hearing_time = gettime();
			sound = self combatSoundGoal();
			if ( isdefined( sound ) )
			{
				goal = sound;
				self combatDiag( "sound_investigate" );
			}
		}
		self notify( "new_goal_internal" );
	}
	
	self doWalk( goal, dist, isScriptGoal );
	self.bot.towards_goal = undefined;
	self.bot.next_wp = -1;
	self.bot.second_next_wp = -1;
}

/*
	This is the main walking logic for the bot.
*/
walk()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	for ( ;; )
	{
		wait 0.05;
		
		self botSetMoveTo( self.origin );
		
		if ( !getdvarint( "bots_play_move" ) )
		{
			continue;
		}
		
		if ( level.gameended || !gameflag( "prematch_done" ) || self.bot.isfrozen || self.bot.stop_move )
		{
			continue;
		}
		
		if ( self isusingremote() )
		{
			continue;
		}
		
		if ( self maps\mp\_flashgrenades::isflashbanged() )
		{
			self.bot.last_next_wp = -1;
			self.bot.last_second_next_wp = -1;
			self botSetMoveTo( self.origin + self getvelocity() * 500 );
			continue;
		}
		
		self walk_loop();
	}
}

/*
	The bot will strafe left or right from their enemy.
*/
strafe( target )
{
	self endon( "kill_goal" );
	self thread killWalkOnEvents();
	
	pos = self.origin;
	if ( self phase12Fair() )
	{
		if ( !isdefined( self.bot.target ) || self.bot.target.entity != target )
			return;
		pos = self.bot.target.last_seen_pos;
	}
	else
		pos = target.origin;
	angles = vectortoangles( vectornormalize( pos - self.origin ) );
	anglesLeft = ( 0, angles[ 1 ] + 90, 0 );
	anglesRight = ( 0, angles[ 1 ] - 90, 0 );
	
	myOrg = self.origin + ( 0, 0, 16 );
	left = myOrg + anglestoforward( anglesLeft ) * 500;
	right = myOrg + anglestoforward( anglesRight ) * 500;
	
	traceLeft = bullettrace( myOrg, left, false, self );
	traceRight = bullettrace( myOrg, right, false, self );
	
	strafe = traceLeft[ "position" ];
	
	if ( traceRight[ "fraction" ] > traceLeft[ "fraction" ] )
	{
		strafe = traceRight[ "position" ];
	}
	
	self.bot.last_next_wp = -1;
	self.bot.last_second_next_wp = -1;
	self botSetMoveTo( strafe );
	wait 2;
	self notify( "kill_goal" );
}

/*
	Will kill the goal when the bot made it to its goal.
*/
watchOnGoal( goal, dis )
{
	self endon( "disconnect" );
	self endon( "death" );
	self endon( "kill_goal" );
	
	while ( distancesquared( self.origin, goal ) > dis )
	{
		wait 0.05;
	}
	
	self notify( "goal_internal" );
}

/*
	Cleans up the astar nodes when the goal is killed.
*/
cleanUpAStar()
{
	self endon( "cleanup_astar" );
	self waittill_any( "death", "disconnect", "kill_goal", "goal_internal", "finished_goal" );
	self releaseAStar();
}

releaseAStar()
{
	if ( isdefined( self.bot.astar ) && isdefined( self.bot.astar_team ) )
	{
		for ( i = self.bot.astar.size - 1; i >= 0; i-- )
			RemoveWaypointUsage( self.bot.astar[ i ], self.bot.astar_team );
	}
	self.bot.astar = [];
	self.bot.astar_team = undefined;
}

/*
	Calls the astar search algorithm for the path to the goal.
*/
initAStar( goal )
{
	team = undefined;
	
	if ( level.teambased )
	{
		team = self.team;
	}
	
	activeFailures = [];
	now = gettime();
	for ( i = 0; i < self.bot.failed_edges.size; i++ )
	{
		edge = self.bot.failed_edges[ i ];
		if ( edge.until > now )
		{
			activeFailures[ edge.from + ":" + edge.to ] = true;
		}
	}
	self notify( "cleanup_astar" );
	self releaseAStar();
	self.bot.astar = AStarSearch( self.origin, goal, team, self.bot.greedy_path, activeFailures );
	self.bot.astar_team = team;
	
	if ( isdefined( team ) )
	{
		self thread cleanUpAStar();
	}
	
	return self.bot.astar.size - 1;
}

/*
	Cleans up the astar nodes for one node.
*/
removeAStar()
{
	remove = self.bot.astar.size - 1;
	
	if ( isdefined( self.bot.astar_team ) )
	{
		RemoveWaypointUsage( self.bot.astar[ remove ], self.bot.astar_team );
	}
	
	self.bot.astar[ remove ] = undefined;
	
	return self.bot.astar.size - 1;
}

/*
	Will stop the goal walk when an enemy is found or flashed or a new goal appeared for the bot.
*/
killWalkOnEvents()
{
	self endon( "kill_goal" );
	self endon( "disconnect" );
	self endon( "death" );
	
	self waittill_any( "flash_rumble_loop", "new_enemy", "new_goal_internal", "goal_internal", "bad_path_internal" );
	
	waittillframeend;
	
	self notify( "kill_goal" );
}

/*
	Does the notify for goal completion for outside scripts
*/
doWalkScriptNotify()
{
	self endon( "disconnect" );
	self endon( "death" );
	self endon( "kill_goal" );
	
	if ( self waittill_either_return( "goal_internal", "bad_path_internal" ) == "goal_internal" )
	{
		self notify( "goal" );
	}
	else
	{
		self notify( "bad_path" );
	}
}

/*
	Will walk to the given goal when dist near. Uses AStar path finding with the level's nodes.
*/
doWalk( goal, dist, isScriptGoal )
{
	level endon ( "game_ended" );
	self endon( "kill_goal" );
	self endon( "goal_internal" ); // so that the watchOnGoal notify can happen same frame, not a frame later
	
	dist *= dist;
	
	if ( isScriptGoal )
	{
		self thread doWalkScriptNotify();
	}
	
	self thread killWalkOnEvents();
	self thread watchOnGoal( goal, dist );
	
	self.bot.walk_edge_from = -1;
	current = self initAStar( goal );
	
	// skip waypoints we already completed to prevent rubber banding
	if ( current > 0 && self.bot.astar[ current ] == self.bot.last_next_wp && self.bot.astar[ current - 1 ] == self.bot.last_second_next_wp )
	{
		self.bot.walk_edge_from = self.bot.astar[ current ];
		current = self removeAStar();
	}
	
	if ( current >= 0 )
	{
		// check if a waypoint is closer than the goal
		if ( distancesquared( self.origin, level.waypoints[ self.bot.astar[ current ] ].origin ) < distancesquared( self.origin, goal ) || distancesquared( level.waypoints[ self.bot.astar[ current ] ].origin, playerphysicstrace( self.origin + ( 0, 0, 32 ), level.waypoints[ self.bot.astar[ current ] ].origin, false, self ) ) > 1.0 )
		{
			while ( current >= 0 )
			{
				self.bot.next_wp = self.bot.astar[ current ];
				self.bot.second_next_wp = -1;
				
				if ( current > 0 )
				{
					self.bot.second_next_wp = self.bot.astar[ current - 1 ];
				}
				
				self notify( "new_static_waypoint" );
				
				if ( !self movetowards( level.waypoints[ self.bot.next_wp ].origin ) )
				{
					return;
				}
				self.bot.walk_edge_from = self.bot.next_wp;
				self.bot.last_next_wp = self.bot.next_wp;
				self.bot.last_second_next_wp = self.bot.second_next_wp;
				
				current = self removeAStar();
			}
		}
	}
	
	self.bot.next_wp = -1;
	self.bot.second_next_wp = -1;
	self.bot.walk_edge_from = -1;
	self notify( "finished_static_waypoints" );
	
	if ( distancesquared( self.origin, goal ) > dist )
	{
		self.bot.last_next_wp = -1;
		self.bot.last_second_next_wp = -1;
		if ( !self movetowards( goal ) )
		{
			return;
		}
	}
	
	self notify( "finished_goal" );
	
	wait 1;
	
	if ( distancesquared( self.origin, goal ) > dist )
	{
		self notify( "bad_path_internal" );
	}
}

/*
	Will move towards the given goal. Will try to not get stuck by crouching, then jumping and then strafing around objects.
*/
movetowards( goal )
{
	if ( !isdefined( goal ) )
	{
		return false;
	}
	
	self.bot.towards_goal = goal;
	
	lastOri = self.origin;
	bestDist = distance( self.origin, goal );
	noProgress = 0;
	checkInterval = getdvarint( "bots_nav_check_ms" );
	if ( checkInterval < 2000 || checkInterval > 5000 )
	{
		checkInterval = 2000;
	}
	stucks = 0;
	timeslow = 0;
	time = 0;
	
	if ( self.bot.issprinting )
	{
		tempGoalDist = level.bots_goaldistance * 2;
	}
	else
	{
		tempGoalDist = level.bots_goaldistance;
	}
	
	while ( distancesquared( self.origin, goal ) > tempGoalDist )
	{
		self botSetMoveTo( goal );
		
		if ( time >= checkInterval )
		{
			time = 0;
			
			currentDist = distance( self.origin, goal );
			if ( bestDist - currentDist >= 24 || self.bot.climbing )
			{
				bestDist = currentDist;
				noProgress = 0;
			}
			else
			{
				noProgress++;
			}
			if ( !self.bot.climbing && ( distancesquared( self.origin, lastOri ) < 32 * 32 || noProgress >= 3 ) )
			{
				stucks++;
				
				randomDir = self getRandomLargestStafe( stucks );
				
				self BotNotifyBotEvent( "stuck" );
				
				self botSetMoveTo( randomDir );
				wait 0.75;
				self stand();
				
				self.bot.last_next_wp = -1;
				self.bot.last_second_next_wp = -1;
			}
			
			else
			{
				stucks = 0;
			}
			
			lastOri = self.origin;
		}
		else if ( !self.bot.climbing && timeslow > 0 && ( timeslow % 1000 ) == 0 )
		{
			self thread doMantle();
		}
		else if ( !self.bot.climbing && time == 1250 )
		{
			if ( distancesquared( self.origin, lastOri ) < 32 * 32 )
			{
				self crouch();
			}
		}
		else if ( !self.bot.climbing && time == 1500 )
		{
			if ( distancesquared( self.origin, lastOri ) < 32 * 32 )
			{
				// check if directly above or below
				if ( abs( goal[ 2 ] - self.origin[ 2 ] ) > 64 && getConeDot( goal + ( 1, 1, 0 ), self.origin + ( -1, -1, 0 ), vectortoangles( ( goal[ 0 ], goal[ 1 ], self.origin[ 2 ] ) - self.origin ) ) < 0.64 && distancesquared2D( self.origin, goal ) < 32 * 32 )
				{
					stucks = 2;
				}
			}
		}
		
		wait 0.05;
		time += 50;
		
		if ( lengthsquared( self getvelocity() ) < 1000 )
		{
			timeslow += 50;
		}
		else
		{
			timeslow = 0;
		}
		
		if ( self.bot.issprinting )
		{
			tempGoalDist = level.bots_goaldistance * 2;
		}
		else
		{
			tempGoalDist = level.bots_goaldistance;
		}
		
		if ( stucks >= 2 )
		{
			if ( self.bot.walk_edge_from >= 0 && self.bot.next_wp >= 0 && self.bot.walk_edge_from != self.bot.next_wp )
			{
				self rememberFailedEdge( self.bot.walk_edge_from, self.bot.next_wp );
			}
			self.bot.towards_goal = undefined;
			self stand();
			self notify( "bad_path_internal" );
			return false;
		}
	}
	
	self.bot.towards_goal = undefined;
	self notify( "completed_move_to" );
	return true;
}

/*
	Remember up to eight directed failed connections per life.
*/
rememberFailedEdge( from, to )
{
	duration = getdvarint( "bots_nav_penalty_ms" );
	if ( duration < 1000 || duration > 60000 )
	{
		duration = 15000;
	}
	now = gettime();
	slot = -1;
	for ( i = 0; i < self.bot.failed_edges.size; i++ )
	{
		edge = self.bot.failed_edges[ i ];
		if ( edge.from == from && edge.to == to )
		{
			slot = i;
			break;
		}
		if ( slot == -1 && edge.until <= now )
		{
			slot = i;
		}
	}
	if ( slot == -1 )
	{
		if ( self.bot.failed_edges.size < 8 )
		{
			slot = self.bot.failed_edges.size;
		}
		else
		{
			slot = self.bot.failed_edge_cursor;
			self.bot.failed_edge_cursor = ( slot + 1 ) % 8;
		}
	}
	edge = spawnstruct();
	edge.from = from;
	edge.to = to;
	edge.until = now + duration;
	self.bot.failed_edges[ slot ] = edge;
	if ( getdvarint( "bots_nav_diag" ) )
	{
		if ( getdvarint( "bots_diag_summary" ) )
			BotDiagCount( "failed_edge" );
		else
			BotBuiltinPrintConsole( "BWNAV|failed_edge|map=" + getdvar( "mapname" ) + ";from=" + from + ";to=" + to + ";time=" + now );
	}
}

/*
	Bots do the mantle
*/
doMantle()
{
	self endon( "disconnect" );
	self endon( "death" );
	self endon( "kill_goal" );
	
	self jump();
	
	wait 0.35;
	
	self jump();
}

/*
	Will return the pos of the largest trace from the bot.
*/
getRandomLargestStafe( dist )
{
	// find a better algo?
	traces = NewHeap( ::HeapTraceFraction );
	myOrg = self.origin + ( 0, 0, 16 );
	
	traces HeapInsert( bullettrace( myOrg, myOrg + ( -100 * dist, 0, 0 ), false, self ) );
	traces HeapInsert( bullettrace( myOrg, myOrg + ( 100 * dist, 0, 0 ), false, self ) );
	traces HeapInsert( bullettrace( myOrg, myOrg + ( 0, 100 * dist, 0 ), false, self ) );
	traces HeapInsert( bullettrace( myOrg, myOrg + ( 0, -100 * dist, 0 ), false, self ) );
	traces HeapInsert( bullettrace( myOrg, myOrg + ( -100 * dist, -100 * dist, 0 ), false, self ) );
	traces HeapInsert( bullettrace( myOrg, myOrg + ( -100 * dist, 100 * dist, 0 ), false, self ) );
	traces HeapInsert( bullettrace( myOrg, myOrg + ( 100 * dist, -100 * dist, 0 ), false, self ) );
	traces HeapInsert( bullettrace( myOrg, myOrg + ( 100 * dist, 100 * dist, 0 ), false, self ) );
	
	toptraces = [];
	
	top = traces.data[ 0 ];
	toptraces[ toptraces.size ] = top;
	traces HeapRemove();
	
	while ( traces.data.size && top[ "fraction" ] - traces.data[ 0 ][ "fraction" ] < 0.1 )
	{
		toptraces[ toptraces.size ] = traces.data[ 0 ];
		traces HeapRemove();
	}
	
	return toptraces[ randomint( toptraces.size ) ][ "position" ];
}

/*
	Bot will hold breath if true or not
*/
holdbreath( what )
{
	if ( what )
	{
		self BotBuiltinBotAction( "+holdbreath" );
	}
	else
	{
		self BotBuiltinBotAction( "-holdbreath" );
	}
}

/*
	Bot will sprint.
*/
sprint()
{
	self endon( "death" );
	self endon( "disconnect" );
	self notify( "bot_sprint" );
	self endon( "bot_sprint" );
	
	self BotBuiltinBotAction( "+sprint" );
	wait 0.05;
	self BotBuiltinBotAction( "-sprint" );
}

/*
	Performs melee target
*/
do_knife_target( target )
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "bot_knife" );
	
	if ( !getdvarint( "aim_automelee_enabled" ) || !self isonground() || self getstance() == "prone" || self inLastStand() )
	{
		self.bot.knifing_target = undefined;
		self BotBuiltinBotMeleeParams( 0, 0 );
		return;
	}
	
	if ( !isdefined( target ) || !isplayer( target ) )
	{
		self.bot.knifing_target = undefined;
		self BotBuiltinBotMeleeParams( 0, 0 );
		return;
	}
	
	if ( self phase12Fair() )
	{
		self.bot.knifing_target = undefined;
		self BotBuiltinBotMeleeParams( 0, 0 );
		return;
	}
	dist = distance( target.origin, self.origin );
	
	if ( !self _hasperk( "specialty_extendedmelee" ) && dist > getdvarfloat( "aim_automelee_range" ) )
	{
		self.bot.knifing_target = undefined;
		self BotBuiltinBotMeleeParams( 0, 0 );
		return;
	}
	
	self.bot.knifing_target = target;
	
	angles = vectortoangles( target.origin - self.origin );
	self BotBuiltinBotMeleeParams( angles[ 1 ], dist );
	
	wait 1;
	
	self.bot.knifing_target = undefined;
	self BotBuiltinBotMeleeParams( 0, 0 );
}

/*
	Bot will knife.
*/
knife( target )
{
	self endon( "death" );
	self endon( "disconnect" );
	self notify( "bot_knife" );
	self endon( "bot_knife" );
	
	self thread do_knife_target( target );
	
	self.bot.isknifing = true;
	self.bot.isknifingafter = true;
	
	self BotBuiltinBotAction( "+melee" );
	wait 0.05;
	self BotBuiltinBotAction( "-melee" );
	
	self.bot.isknifing = false;
	
	wait 1;
	
	self.bot.isknifingafter = false;
}

/*
	Bot will reload.
*/
reload()
{
	self endon( "death" );
	self endon( "disconnect" );
	self notify( "bot_reload" );
	self endon( "bot_reload" );
	
	self BotBuiltinBotAction( "+reload" );
	wait 0.05;
	self BotBuiltinBotAction( "-reload" );
}

/*
	Bot will hold the frag button for a time
*/
frag( time )
{
	self endon( "death" );
	self endon( "disconnect" );
	self notify( "bot_frag" );
	self endon( "bot_frag" );
	
	if ( !isdefined( time ) )
	{
		time = 0.05;
	}
	
	self BotBuiltinBotAction( "+frag" );
	self.bot.isfragging = true;
	self.bot.isfraggingafter = true;
	
	if ( time )
	{
		wait time;
	}
	
	self BotBuiltinBotAction( "-frag" );
	self.bot.isfragging = false;
	
	wait 1.25;
	self.bot.isfraggingafter = false;
}

/*
	Bot will hold the 'smoke' button for a time.
*/
smoke( time )
{
	self endon( "death" );
	self endon( "disconnect" );
	self notify( "bot_smoke" );
	self endon( "bot_smoke" );
	
	if ( !isdefined( time ) )
	{
		time = 0.05;
	}
	
	self BotBuiltinBotAction( "+smoke" );
	self.bot.issmoking = true;
	self.bot.issmokingafter = true;
	
	if ( time )
	{
		wait time;
	}
	
	self BotBuiltinBotAction( "-smoke" );
	self.bot.issmoking = false;
	
	wait 1.25;
	self.bot.issmokingafter = false;
}

/*
	Bot will press use for a time.
*/
use( time )
{
	self endon( "death" );
	self endon( "disconnect" );
	self notify( "bot_use" );
	self endon( "bot_use" );
	
	if ( !isdefined( time ) )
	{
		time = 0.05;
	}
	
	self BotBuiltinBotAction( "+activate" );
	
	if ( time )
	{
		wait time;
	}
	
	self BotBuiltinBotAction( "-activate" );
}

/*
	Bot will fire if true or not.
*/
fire( what )
{
	self notify( "bot_fire" );
	
	if ( what )
	{
		self BotBuiltinBotAction( "+fire" );
	}
	else
	{
		self BotBuiltinBotAction( "-fire" );
	}
}

/*
	Bot will fire for a time.
*/
pressFire( time )
{
	self endon( "death" );
	self endon( "disconnect" );
	self notify( "bot_fire" );
	self endon( "bot_fire" );
	
	if ( !isdefined( time ) )
	{
		time = 0.05;
	}
	
	self BotBuiltinBotAction( "+fire" );
	
	if ( time )
	{
		wait time;
	}
	
	self BotBuiltinBotAction( "-fire" );
}

/*
	Bot will ads if true or not.
*/
ads( what )
{
	self notify( "bot_ads" );
	
	if ( what )
	{
		self BotBuiltinBotAction( "+ads" );
	}
	else
	{
		self BotBuiltinBotAction( "-ads" );
	}
}

/*
	Bot will press ADS for a time.
*/
pressADS( time )
{
	self endon( "death" );
	self endon( "disconnect" );
	self notify( "bot_ads" );
	self endon( "bot_ads" );
	
	if ( !isdefined( time ) )
	{
		time = 0.05;
	}
	
	self BotBuiltinBotAction( "+ads" );
	
	if ( time )
	{
		wait time;
	}
	
	self BotBuiltinBotAction( "-ads" );
}

/*
	Bot will jump.
*/
jump()
{
	self endon( "death" );
	self endon( "disconnect" );
	self notify( "bot_jump" );
	self endon( "bot_jump" );
	
	if ( self isusingremote() )
	{
		return;
	}
	
	if ( self getstance() != "stand" )
	{
		self stand();
		wait 1;
	}
	
	self BotBuiltinBotAction( "+gostand" );
	wait 0.05;
	self BotBuiltinBotAction( "-gostand" );
}

/*
	Bot will stand.
*/
stand()
{
	if ( self isusingremote() )
	{
		return;
	}
	
	self BotBuiltinBotAction( "-gocrouch" );
	self BotBuiltinBotAction( "-goprone" );
}

/*
	Bot will crouch.
*/
crouch()
{
	if ( self isusingremote() )
	{
		return;
	}
	
	self BotBuiltinBotAction( "+gocrouch" );
	self BotBuiltinBotAction( "-goprone" );
}

/*
	Bot will prone.
*/
prone()
{
	if ( self isusingremote() || self.hasriotshieldequipped )
	{
		return;
	}
	
	self BotBuiltinBotAction( "-gocrouch" );
	self BotBuiltinBotAction( "+goprone" );
}

/*
	Bot will move towards here
*/
botSetMoveTo( where )
{
	self.bot.moveto = where;
}

/*
	Gets the camera offset for thirdperson
*/
botGetThirdPersonOffset( angles )
{
	offset = ( 0, 0, 0 );
	
	if ( getdvarint( "camera_thirdPerson" ) )
	{
		offset = getdvarvector( "camera_thirdPersonOffset" );
		
		if ( self playerads() >= 1 )
		{
			curweap = self getcurrentweapon();
			
			if ( ( issubstr( curweap, "thermal_" ) || weaponclass( curweap ) == "sniper" ) && !issubstr( curweap, "acog_" ) )
			{
				offset = ( 0, 0, 0 );
			}
			else
			{
				offset = getdvarvector( "camera_thirdPersonOffsetAds" );
			}
		}
		
		// rotate about x             // y cos xangle - z sin xangle                                  // y sin xangle + z cos xangle
		offset = ( offset[ 0 ], offset[ 1 ] * cos( angles[ 2 ] ) - offset[ 2 ] * sin( angles[ 2 ] ), offset[ 1 ] * sin( angles[ 2 ] ) + offset[ 2 ] * cos( angles[ 2 ] ) );
		
		// rotate about y
		offset = ( offset[ 0 ] * cos( angles[ 0 ] ) + offset[ 2 ] * sin( angles[ 0 ] ), offset[ 1 ], ( 0 - offset[ 0 ] ) * sin( angles[ 0 ] ) + offset[ 2 ] * cos( angles[ 0 ] ) );
		
		// rotate about z
		offset = ( offset[ 0 ] * cos( angles[ 1 ] ) - offset[ 1 ] * sin( angles[ 1 ] ), offset[ 0 ] * sin( angles[ 1 ] ) + offset[ 1 ] * cos( angles[ 1 ] ), offset[ 2 ] );
	}
	
	return offset;
}

/*
	Bots will look at the pos
*/
bot_lookat( pos, time, vel, doAimPredict )
{
	self notify( "bots_aim_overlap" );
	self endon( "bots_aim_overlap" );
	self endon( "disconnect" );
	self endon( "death" );
	self endon( "spawned_player" );
	level endon ( "game_ended" );
	
	if ( level.gameended || !gameflag( "prematch_done" ) || self.bot.isfrozen || !getdvarint( "bots_play_aim" ) )
	{
		return;
	}
	
	if ( !isdefined( pos ) )
	{
		return;
	}
	
	if ( !isdefined( doAimPredict ) )
	{
		doAimPredict = false;
	}
	
	if ( !isdefined( time ) )
	{
		time = 0.05;
	}
	
	if ( !isdefined( vel ) )
	{
		vel = ( 0, 0, 0 );
	}
	
	steps = int( time * 20 );
	
	if ( steps < 1 )
	{
		steps = 1;
	}
	
	myAngle = self getplayerangles();
	
	myEye = self geteye(); // get our eye pos
	myEye += self botGetThirdPersonOffset( myAngle ); // account for third person
	
	if ( doAimPredict )
	{
		myEye += ( self getvelocity() * 0.05 ) * ( steps - 1 ); // account for our velocity
		
		pos += ( vel * 0.05 ) * ( steps - 1 ); // add the velocity vector
	}
	
	angles = vectortoangles( ( pos - myEye ) - anglestoforward( myAngle ) );
	
	X = angleclamp180( angles[ 0 ] - myAngle[ 0 ] );
	X = X / steps;
	
	Y = angleclamp180( angles[ 1 ] - myAngle[ 1 ] );
	Y = Y / steps;
	if ( getdvarint( "bots_human_perception" ) && !self isusingremote() )
	{
		turn = getdvarfloat( "bots_human_turn_rate" );
		if ( turn < 90 )
			turn = 90;
		if ( turn > 720 )
			turn = 720;
		factor = self policyBlend( 3, 100 );
		turn = turn * factor / 100.0;
		limit = turn * 0.05;
		if ( X > limit )
			X = limit;
		if ( X < 0 - limit )
			X = 0 - limit;
		if ( Y > limit )
			Y = limit;
		if ( Y < 0 - limit )
			Y = 0 - limit;
	}
	
	for ( i = 0; i < steps; i++ )
	{
		myAngle = ( angleclamp180( myAngle[ 0 ] + X ), angleclamp180( myAngle[ 1 ] + Y ), 0 );
		self BotBuiltinBotAngles( myAngle );
		wait 0.05;
	}
}

/* Optional natural tactical variation. Memory records selections, not outcomes. */
combatNaturalEnabled()
{
	return getdvarint( "bots_personality" ) && getdvarint( "bots_personality_natural" );
}

combatNaturalDelay( base )
{
	if ( !self combatNaturalEnabled() )
	{
		return base;
	}
	return int( base * self.bot.combat_timing_factor / 100 );
}

combatPreferredRange( weap )
{
	base = 512;
	if ( weaponclass( weap ) == "spread" )
	{
		base = 192;
	}
	else if ( weaponclass( weap ) == "sniper" )
	{
		base = 1024;
	}
	if ( self.bot_pers.personality == 1 )
	{
		base = int( base * 80 / 100 );
	}
	else if ( self.bot_pers.personality == 2 )
	{
		base = int( base * 120 / 100 );
	}
	return base;
}

combatRecentGoal( pos )
{
	if ( !self combatNaturalEnabled() )
	{
		return false;
	}
	for ( i = 0; i < self.bot.combat_recent_goals.size; i++ )
	{
		entry = self.bot.combat_recent_goals[ i ];
		if ( gettime() - entry.time < 8000 && distancesquared( pos, entry.pos ) < 64 * 64 )
		{
			return true;
		}
	}
	return false;
}

combatRememberGoal( pos )
{
	if ( !self combatNaturalEnabled() )
	{
		return;
	}
	entry = spawnstruct();
	entry.pos = pos;
	entry.time = gettime();
	self.bot.combat_recent_goals[ self.bot.combat_recent_cursor ] = entry;
	self.bot.combat_recent_cursor = ( self.bot.combat_recent_cursor + 1 ) % 4;
}

/*
	Blend optional learned crouch preference only during visible player combat.
*/
learnedCrouchChance( chance )
{
	chance = self policyBlend( 0, chance );
	if ( !getdvarint( "bots_learned_combat" ) || !isdefined( level.learnedCombat ) || self.bot.climbing || self.bot.prio_objective || self inLastStand() )
		return chance;
	if ( !isdefined( self.bot.target ) || !isdefined( self.bot.target.entity ) || !isplayer( self.bot.target.entity ) || !self.bot.target.trace_time )
		return chance;
	weap = self getcurrentweapon();
	if ( !isdefined( weap ) || weap == "none" )
		return chance;
	class = weaponclass( weap );
	if ( !isdefined( class ) || !isdefined( level.learnedCombat[ class ] ) )
		return chance;
	influence = getdvarint( "bots_learned_combat_influence" );
	if ( influence < 1 || influence > 50 )
		return chance;
	return int( chance + ( level.learnedCombat[ class ] - chance ) * influence / 100.0 );
}

/* A notice is an approximate look direction, never a target or firing permission. */
humanNotice( pos, priority )
{
	if ( !isdefined( self.bot.human_notice_until ) )
		return;
	if ( gettime() < self.bot.human_notice_until && priority <= self.bot.human_notice_priority )
		return;
	self.bot.human_notice_pos = pos;
	self.bot.human_notice_until = gettime() + 700;
	self.bot.human_notice_priority = priority;
}

humanMemoryTime()
{
	ms = getdvarint( "bots_human_memory_ms" );
	if ( ms < 500 )
		ms = 500;
	if ( ms > 5000 )
		ms = 5000;
	if ( self phase12Awareness() )
		ms = max( 500, int( ms * ( 44 + ( self phase12Skill() ) * 8 ) / 100.0 ) );
	return ms;
}

/* Share the current weapon and skill range between acquisition and firing. */
humanEngagementRange( weap )
{
	range = max( 512, min( 15000, getdvarint( "bots_human_vision_range" ) ) );
	if ( getdvarint( "bots_human_weapon_vision" ) )
		range = self humanWeaponRange( range, weap );
	if ( self phase12Awareness() )
		range = int( range * ( 72 + ( self phase12Skill() ) * 4 ) / 100.0 );
	return range;
}

humanWeaponRange( range, weap )
{
	if ( !isdefined( weap ) || weap == "none" )
		return range;
	switch ( weaponclass( weap ) )
	{
		case "spread":
		case "pistol":
			return int( range * 0.65 );
		case "smg":
			return int( range * 0.8 );
		default:
			return range;
	}
}

/* Never grants a target, firing permission, or a new movement destination. */
policyBlend( index, base )
{
	if ( !getdvarint( "bots_learned_policy" ) || !isdefined( level.learnedPolicy ) || self isusingremote() || self.bot.climbing || self.bot.prio_objective || self inLastStand() )
		return base;
	influence = getdvarint( "bots_learned_policy_influence" );
	if ( influence < 1 || influence > 50 )
		return base;
	if ( index == 0 || index == 2 )
	{
		if ( !isdefined( self.bot.target ) || !isdefined( self.bot.target.entity ) || !isplayer( self.bot.target.entity ) || !self.bot.target.trace_time )
			return base;
	}
	weap = self getcurrentweapon();
	if ( !isdefined( weap ) || weap == "none" )
		return base;
	class = weaponclass( weap );
	if ( !isdefined( class ) )
		return base;
	for ( n = 2; n >= 0; n-- )
	{
		if ( !isdefined( level.learnedPolicy[ n ] ) )
			continue;
		profiles = level.learnedPolicy[ n ];
		if ( isdefined( profiles[ class ] ) )
		{
			result = int( base + ( profiles[ class ][ index ] - base ) * influence / 100.0 );
			if ( getdvarint( "bots_policy_diag" ) )
				BotPolicyCount( index, n, result != base );
			return result;
		}
	}
	if ( isdefined( level.learnedPolicy[ 0 ] ) && isdefined( level.learnedPolicy[ 0 ][ "all" ] ) )
	{
		result = int( base + ( level.learnedPolicy[ 0 ][ "all" ][ index ] - base ) * influence / 100.0 );
		if ( getdvarint( "bots_policy_diag" ) )
			BotPolicyCount( index, 3, result != base );
		return result;
	}
	if ( getdvarint( "bots_policy_diag" ) )
		BotPolicyCount( index, 4, false );
	return base;
}

policyAdsDuration()
{
	return 0.05 + ( self policyBlend( 2, 0 ) / 100.0 ) * 0.1;
}


/* Fresh visibility check for ground combat; never expands the target scan cone. */
phase12PlayerVisible( player, bonePos )
{
	if ( !isdefined( player ) || !isplayer( player ) || !isreallyalive( player ) )
		return false;
	if ( level.teambased && self.team == player.team )
		return false;
	eye = self geteye();
	cone = max( 0, min( 0.95, getdvarfloat( "bots_human_vision_dot" ) ) );
	range = self humanEngagementRange( self getcurrentweapon() );
	if ( distancesquared( self.origin, player.origin ) > range * range || getConeDot( player.origin, self.origin, self getplayerangles() ) < cone )
		return false;
	thermal = issubstr( self getcurrentweapon(), "_thermal_" ) && self playerads() >= 0.9 && !self isemped() && !player _hasperk( "specialty_coldblooded" );
	if ( !thermal && !SmokeTrace( eye, player.origin, level.smokeradius ) )
		return false;
	if ( isdefined( bonePos ) )
		return checkTraceForBone( eye, bonePos );
	return checkTraceForBone( eye, player gettagorigin( "j_head" ) ) || checkTraceForBone( eye, player gettagorigin( "j_spineupper" ) );
}

/* Bounded shelter search; respect scripted objectives and movement locks. */
phase12Shelter()
{
	if ( self.bot.prio_objective || isdefined( self.bot.script_goal ) || self.bot.climbing || self inLastStand() || self isusingremote() || isdefined( self.bot.jav_loc ) )
		return false;
	if ( gettime() < self.bot.phase12_air_hold )
		return true;
	if ( gettime() < self.bot.phase12_air_next )
		return false;
	self.bot.phase12_air_next = gettime() + 3000 + randomint( 1000 );
	threat = self phase12AirThreat();
	if ( !threat )
		return false;
	chance = 5 + ( self phase12Skill() ) * 12;
	if ( threat == 1 )
		chance = int( chance * 0.75 );
	if ( getdvarint( "bots_personality" ) && self.bot_pers.personality == 2 )
		chance = min( 95, chance + 10 );
	if ( getdvarint( "bots_personality" ) && self.bot_pers.personality == 1 )
		chance = max( 5, chance - 10 );
	if ( self _hasperk( "specialty_coldblooded" ) )
		chance = int( chance * 0.5 );
	if ( randomint( 100 ) >= chance )
		return false;
	if ( self phase12Roof( self.origin ) )
	{
		self.bot.phase12_air_hold = self.bot.phase12_air_next;
		if ( getdvarint( "bots_diag_summary" ) )
			BotDiagCount( "air_shelter_hold" );
		return true;
	}
	limit = maps\mp\bots\_bot::performanceTacticalLimit();
	if ( limit > 0 && !maps\mp\bots\_bot::performancePermit( "tactical", limit ) )
		return false;
	if ( !level.waypoints.size )
		return false;
	wp = getNearestWaypoint( self.origin );
	if ( !isdefined( wp ) || wp < 0 || wp >= level.waypoints.size )
		return false;
	children = level.waypoints[ wp ].children;
	if ( !isdefined( children ) || !children.size )
		return false;
	best = undefined;
	bestDist = 640 * 640;
	start = randomint( children.size );
	for ( i = 0; i < children.size && i < maps\mp\bots\_bot::performanceCandidateLimit(); i++ )
	{
		child = children[ ( start + i ) % children.size ];
		if ( !isdefined( child ) || child < 0 || child >= level.waypoints.size )
			continue;
		pos = level.waypoints[ child ].origin;
		dist = distancesquared( self.origin, pos );
		if ( dist >= bestDist || dist < 48 * 48 || !self phase12Roof( pos ) )
			continue;
		best = pos;
		bestDist = dist;
	}
	if ( !isdefined( best ) )
		return false;
	if ( getdvarint( "bots_diag_summary" ) )
		BotDiagCount( "air_shelter_selected" );
	else
		self combatDiag( "air_shelter_selected" );
	self doWalk( best, 24, false );
	self.bot.towards_goal = undefined;
	self.bot.next_wp = -1;
	self.bot.second_next_wp = -1;
	return true;
}

/* Wake normal navigation once when a new air threat arrives; no extra pathfinding. */
phase12AirInterrupt()
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );
	previous = 0;
	for ( ;; )
	{
		wait 2 + randomint( 10 ) * 0.1;
		if ( !getdvarint( "bots_air_shelter" ) )
			continue;
		threat = self phase12AirThreat();
		if ( threat && threat != previous && !self.bot.prio_objective && !isdefined( self.bot.script_goal ) && !self.bot.climbing && !self.bot.isfrozen && !self.bot.stop_move && !self isusingremote() )
		{
			self.bot.phase12_air_next = 0;
			self notify( "kill_goal" );
		}
		previous = threat;
	}
}
