export const fa = (n: number) => Number(n).toLocaleString('fa-IR', { maximumFractionDigits: 0 });

export const toman = (n: number) => `${fa(n)} تومان`;

export const dateFa = (iso: string | null | undefined) => {
	if (!iso) return '';
	const d = new Date(iso.replace(' ', 'T'));
	return Number.isNaN(d.getTime()) ? '' : d.toLocaleDateString('fa-IR', { year: 'numeric', month: 'long', day: 'numeric' });
};

/** Persian text for the error codes the API returns. */
const MESSAGES: Record<string, string> = {
	invalid: 'کد معتبر نیست.',
	used: 'این کد قبلاً استفاده شده است.',
	low: 'موجودی کیف پول کافی نیست.',
	no_user: 'کاربری با این مشخصات پیدا نشد.',
	coupon: 'این تخفیف معتبر نیست یا منقضی شده است.',
	coupon_plan: 'تخفیف فقط برای اشتراک ماهانه است.',
	amount: 'مبلغ درست نیست (حداقل ۱۰٬۰۰۰ تومان).',
	self: 'نمی‌توانی به خودت پول بدهی.',
	streak: 'برای گردونه باید هفت روز پشت‌سرهم درس بخوانی.',
	wait: 'گردونه هر هفته یک بار می‌چرخد.',
	already: 'قبلاً کد معرفی ثبت شده است.',
	limited: 'از این نشانی امروز تعداد دعوت‌ها به حد مجاز رسیده است.',
	no_room: 'اتاق پیدا نشد.',
	started: 'این بازی شروع شده است.',
	full: 'اتاق پر است.',
	forbidden: 'این کار فقط با میزبان اتاق ممکن است.',
	not_in_room: 'ابتدا وارد اتاق شو.',
	not_running: 'بازی هنوز شروع نشده است.',
	not_enough_words: 'واژهٔ کافی برای این بازی وجود ندارد.',
	no_language: 'زبان پیدا نشد.',
	decided: 'این درخواست قبلاً بررسی شده است.',
	speech_unavailable: 'صدا هنوز فعال نشده است.',
	'Failed to fetch': 'اتصال به سرور برقرار نشد.'
};

export const errorText = (e: unknown, fallback = 'کاری انجام نشد. دوباره تلاش کن.') => {
	const code = (e as { code?: string })?.code ?? (e instanceof Error ? e.message : '');
	return MESSAGES[code] ?? fallback;
};
