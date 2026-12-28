<script lang="ts">
	import { goto } from '$app/navigation';
	import { scheduleBulkPath } from '$lib/nav/pages';
	import Button from '$lib/components/button/Button.svelte';
	import ButtonRow from '$lib/components/button/ButtonRow.svelte';
	import MoreButton from '$lib/components/button/MoreButton.svelte';
	import ManageShell from '$lib/features/manage/ManageShell.svelte';
	import ScheduleView from '$lib/features/schedule/components/ScheduleView.svelte';
	import { DayEdit } from '$lib/features/schedule/day-edit.svelte';
	import { ScheduleState } from '$lib/features/schedule/schedule.svelte';
	import { scheduleText } from '$lib/text/schedule';
	import { pageText } from '$lib/text/pages';
	import { access } from '$lib/auth/access.svelte';
	import AttendanceRemovalDialog from '$lib/features/attendance-list/components/AttendanceRemovalDialog.svelte';
	import { attendanceRemovalText } from '$lib/text/attendance-removal';

	const schedule = new ScheduleState();
	const edit = new DayEdit(schedule);
	let removing = $state(false);
</script>

<ManageShell
	manage={schedule}
	filters={schedule.filters}
	title={pageText.scheduleTitle}
	description={pageText.scheduleDescription}
	loadingText={pageText.loadingSchedule}
>
	{#snippet actions()}
		{#if schedule.canArrange}
			<Button label={scheduleText.arrangeAction} icon="calendar-plus" variant="primary" onclick={() => edit.arrange()} />
			<!-- Keduanya bekerja pada tabel, yang di HP diganti daftar karyawan. -->
			<ButtonRow class="max-tablet:hidden">
				<Button label={pageText.bulkEntry} icon="list-details" onclick={() => void goto(scheduleBulkPath())} />
				{#if schedule.view === 'list'}<MoreButton selection={schedule.selection} />{/if}
			</ButtonRow>
		{/if}
		{#if access.allows('mark_attendance')}
			<Button label={attendanceRemovalText.open} icon="trash" variant="danger" onclick={() => (removing = true)} />
		{/if}
	{/snippet}
	{#snippet children()}
		<ScheduleView {schedule} {edit} />
	{/snippet}
</ManageShell>

{#if removing}
	<AttendanceRemovalDialog onclose={() => (removing = false)} onremoved={() => void schedule.load()} />
{/if}
